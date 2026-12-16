"""Sync selected directories without executing code from upstream repositories."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "upstreams.json"
SKILLS = ROOT / "skills"
MANUAL = {"global/storage-analyzer", "global/leader", "project/test-audit",
          "project/pstack/regression-test", "global/retro"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", repo, *args], check=True, input=data,
                          stdout=subprocess.PIPE).stdout


def merge_text(base, local, new, folder, path):
    require(b"\0" not in base + local + new, "binary conflict")
    for name, data in zip(("base", "local", "new"), (base, local, new)):
        (folder / name).write_bytes(data)
    proc = subprocess.run(["git", "merge-file", "-p", "--diff3", "local", "base", "new"],
                          cwd=folder, stdout=subprocess.PIPE)
    require(proc.returncode == 0, f"{path}: conflicting changes, manual review required")
    return proc.stdout


def merge(base, local, new, folder):
    result = {}
    for path in sorted(base.keys() | local.keys() | new.keys()):
        b, l, n = base.get(path), local.get(path), new.get(path)
        if l == b:
            value = n
        elif n == b or l == n:
            value = l
        else:
            require(b and l and n, f"{path}: concurrent addition or deletion")
            mode = n[0] if l[0] == b[0] else l[0]
            value = mode, merge_text(b[1], l[1], n[1], folder, path)
        if value:
            result[path] = value
    return result


def validate(dest, files):
    text = files["SKILL.md"][1].decode()
    require(text.startswith("---\n") and "\n---\n" in text, "missing frontmatter")
    meta = yaml.safe_load(text.split("\n---\n", 1)[0])
    require(meta["name"] == Path(dest).name and meta["description"].strip(), "invalid metadata")
    if dest == "global/code-review":
        require("setup-matt-pocock-skills" not in text and
                meta.get("disable-model-invocation") is not True,
                "code-review must work independently and remain callable by Matt")
    if dest in MANUAL:
        policy = yaml.safe_load(files["agents/openai.yaml"][1])
        require(meta.get("disable-model-invocation") is True and
                policy["policy"]["allow_implicit_invocation"] is False, "manual invocation lost")
    for path, (_, content) in files.items():
        require(path == "SKILL.md" or not path.endswith("/SKILL.md"), "nested skill")
        if not path.endswith(".md"):
            continue
        body = content.decode()
        require(not re.search(r"^(<<<<<<<|>>>>>>>|\|{7}) ", body, re.M), "conflict markers")
        if dest == "project/test-audit":
            require(not re.search(r"openclaw-testing|\.\./\.\./.*docs/|scripts/check-changed", body),
                    "external audit dependency")
        if dest == "global/retro":
            require("writing-for-agents" not in body, "external retro dependency")
        if dest.startswith("project/pstack/"):
            require(not re.search(r"(?<![\w-])tdd(?![\w-])", body), "old pstack skill name")


def snapshot(repo, rev, source):
    raw = git(repo, "ls-tree", "-rz", rev, "--", source)
    blobs = {}
    for row in raw.split(b"\0")[:-1]:
        info, name = row.decode().split("\t", 1)
        mode, kind, oid = info.split()
        rel = name.removeprefix(source + "/")
        require(mode in ("100644", "100755") and kind == "blob" and
                not re.search(r"[\\\x00-\x1f]", rel) and
                all(x not in ("", ".", "..", ".git", ".github", ".gitattributes",
                              ".gitmodules") for x in rel.lower().split("/")), "unsafe path or mode")
        blobs[rel] = (int(mode, 8) & 0o777, oid)
    require("SKILL.md" in blobs, "missing upstream skill")
    # Prefetch the selected blobs in one request even in a partial clone.
    ids = "".join(oid + "\n" for _, oid in blobs.values()).encode()
    git(repo, "fetch", "-q", "--no-tags", "--no-write-fetch-head", "--stdin", "origin", data=ids)
    return {path: (mode, git(repo, "cat-file", "blob", oid))
            for path, (mode, oid) in blobs.items()}


def local_files(target):
    return {str(p.relative_to(target)): (p.stat().st_mode & 0o755, p.read_bytes())
            for p in target.rglob("*") if p.is_file()}


def fetch(repo, ref):
    git(repo, "fetch", "-q", "--depth=1", "--filter=blob:none", "--no-tags", "origin", ref)
    return git(repo, "rev-parse", "FETCH_HEAD").decode().strip()


def plan(repo, config, folder, names, report, upstream):
    head = fetch(repo, "HEAD")
    sources = config["skills"]
    paths = ["skills"] if "discover" in config else list(sources)
    trees, discovered = {}, set()
    for record in git(repo, "ls-tree", "-rtz", head, "--", *paths).split(b"\0")[:-1]:
        info, path = record.decode().split("\t", 1)
        if info.startswith("040000 "):
            trees[path] = info.split()[2]
        if "discover" in config and path.endswith("/SKILL.md"):
            discovered.add(path.removesuffix("/SKILL.md"))
    for source in sorted(sources.keys() | discovered):
        entry = sources.get(source)
        if entry and entry["tree"] == trees.get(source):
            continue
        try:
            require(re.fullmatch(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*", source), "unsafe name")
            name = source.split("/")[-1]
            dest = entry["dest"] if entry else config["discover"] + "/" + name
            target = SKILLS / dest
            require(source in trees, "removed or moved upstream")
            if not entry:
                require(re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64
                        and name not in names and not target.exists(), "name collision or invalid name")
            else:
                require((target / "SKILL.md").exists(), "locally removed or moved")
            base = {}
            if entry:
                rev = entry["base"]
                if not (folder / rev).exists():
                    fetch(repo, rev)
                    (folder / rev).touch()
                require(git(repo, "rev-parse", rev + ":" + source).decode().strip() == entry["tree"],
                        "base mismatch")
                base = snapshot(repo, rev, source)
            new = snapshot(repo, head, source)
            local = local_files(target)
            result = merge(base, local, new, folder)
            if dest.startswith("project/pstack/"):
                for path, (mode, data) in result.items():
                    if path.endswith(".md"):
                        result[path] = mode, re.sub(rb"(?<![\w-])tdd(?![\w-])", b"regression-test", data)
            validate(dest, result)
        except Exception as exc:
            base_url = f"https://github.com/{upstream}"
            if entry:
                links = (f"[本地版本](https://github.com/tttnny/my-skills/tree/main/skills/{entry['dest']}) · "
                         f"[上游基线]({base_url}/tree/{entry['base']}/{source}) · "
                         f"[上游差异]({base_url}/compare/{entry['base']}...{head})")
            else:
                links = "新增技能"
            if source in trees and re.fullmatch(r"[a-zA-Z0-9_/-]+", source):
                links += f" · [上游最新版本]({base_url}/tree/{head}/{source})"
            report.append((source, str(exc), links))
            continue
        names.add(target.name)
        yield target, local, result
        sources[source] = dict(base=head, dest=dest, tree=trees[source])


def main():
    config = json.loads(LOCK.read_text())
    require(not SKILLS.is_symlink() and not any(p.is_symlink() for p in SKILLS.rglob("*")),
            "local symlinks unsupported")
    names = {p.parent.name for p in SKILLS.rglob("SKILL.md")}
    errors = []
    (ROOT / "tmp").mkdir(exist_ok=True)
    for upstream, settings in config.items():
        print("Checking", upstream, flush=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as temp:
            folder = Path(temp)
            repo = folder / "repo"
            repo.mkdir()
            git(repo, "init", "-q")
            git(repo, "remote", "add", "origin", f"https://github.com/{upstream}.git")
            git(repo, "config", "remote.origin.promisor", "true")
            git(repo, "config", "remote.origin.partialclonefilter", "blob:none")
            issues = []
            try:
                updates = list(plan(repo, settings, folder, names, issues, upstream))
            except subprocess.CalledProcessError as exc:
                errors.append((upstream, str(exc), ""))
                continue
            errors.extend((f"{upstream}/{src}", reason, links) for src, reason, links in issues)
            for target, local, result in updates:
                print("Sync", target.relative_to(ROOT))
                for path in local.keys() - result.keys():
                    (target / path).unlink()
                for path, (mode, data) in result.items():
                    file = target / path
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(data)
                    file.chmod(mode)
    LOCK.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n")
    if errors:
        summary = ["## 待人工审查", "", "以下项目保留原版本，未推进同步基线。", ""]
        for source, reason, links in errors:
            print("Pending:", repr((source, reason)))
            safe = re.sub(r"[^a-zA-Z0-9_./: ,()\-]", "?", f"{source}: {reason}")[:500]
            summary.extend([f"- `{safe}`", f"  {links}", ""])
        if "GITHUB_STEP_SUMMARY" in os.environ:
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
                print("\n".join(summary), file=out)
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                print("pending=true", file=out)
        else:
            sys.exit(1)


if __name__ == "__main__":
    main()
