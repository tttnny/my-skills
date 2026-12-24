"""Sync selected directories without executing code from upstream repositories."""
import json
import os
import posixpath
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "upstreams.json"
SKILLS = ROOT / "skills"
AUTO_GLOBAL = {"answer-me-with-html", "writing-for-agents", "ajiang-git-commit-pr"}


def pstack_dependencies():
    # Check explicit commands, skill names and paths even in scripts and templates.
    pstack = {p.parent.name for p in (SKILLS / "global/pstack").rglob("SKILL.md")}
    pstack.update({"poteto-agent", "session-pickup", "regression-test"})
    return pstack


def validate_global_refs(path, body, pstack):
    # URLs may contain command-like segments such as /docs/arena.
    body = re.sub(r"https?://[^\s<>\x60)]+", "", body)
    for name in sorted(pstack):
        token = re.escape(name)
        if "-" in name:
            pattern = rf"(?<![\w-]){token}(?![\w-])"
        else:
            call = r"(?:/|(?:skill(?: named)? |调用|执行)\s*[`*'\"]*)"
            pattern = rf"{call}{token}(?![a-z0-9_-])|`{token}`|\b{token} skill\b"
        require(not re.search(pattern, body, re.I), f"{path}: pstack dependency {name}")
    require(not re.search(r"project/pstack|pstack-models|/pstack\b", body, re.I),
            f"{path}: pstack dependency")


def markdown_prose(body):
    # Templates in fenced code are examples, not links or headings in the page.
    return re.sub(r"^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", body, flags=re.M | re.S)


def heading_ids(body):
    ids = set()
    for heading in re.findall(r"^ {0,3}#{1,6}[ \t]+(.+)$", markdown_prose(body), re.M):
        slug = re.sub(r"[^\w -]", "", heading.strip().lower()).replace(" ", "-")
        anchor = slug
        i = 0
        while anchor in ids:
            i += 1
            anchor = f"{slug}-{i}"
        ids.add(anchor)
    return ids


def validate_links(dest, path, body, files):
    # Relative links are resolved in the installed group, not the source repository.
    group = posixpath.dirname(dest) + "/"
    for ref in re.findall(r"\]\(([^()\s]+)\)", markdown_prose(body)):
        if ":" in ref or ref.startswith(("/", "<")):
            continue
        href, _, anchor = ref.partition("#")
        target = posixpath.join(dest, path)
        if href:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(target), unquote(href)))
        content = None
        if target.startswith(dest + "/"):
            local = target[len(dest) + 1:]
            found = local in files or any(key.startswith(local + "/") for key in files)
            if anchor and local in files:
                content = files[local][1]
        else:
            found = target.startswith(group) and (SKILLS / target).exists()
            if found and anchor and target.endswith(".md"):
                content = (SKILLS / target).read_bytes()
        require(found, f"{dest}/{path}: unresolved installed reference {ref}")
        if anchor and target.endswith(".md"):
            require(content is not None and unquote(anchor) in heading_ids(content.decode()),
                    f"{dest}/{path}: missing heading {ref}")


def validate_catalog(config):
    manifests = list(SKILLS.rglob("SKILL.md"))
    names = {p.parent.name for p in manifests}
    require(len(names) == len(manifests), "duplicate skill name")
    destinations = [entry["dest"] for group in config.values() for entry in group["skills"].values()]
    require(len(set(destinations)) == len(destinations), "duplicate destination")
    for dest in destinations:
        require((SKILLS / dest / "SKILL.md").is_file(), f"missing destination {dest}")
    for manifest in manifests:
        dest = manifest.parent.relative_to(SKILLS).as_posix()
        validate(dest, local_files(manifest.parent))
    return names


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe_source(source):
    return all(
        re.fullmatch(r"\.?[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*", part)
        and part.lower() not in {".", "..", ".git", ".github", ".gitattributes", ".gitmodules"}
        for part in source.split("/")
    )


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
    if dest.startswith("global/") and meta["name"] in AUTO_GLOBAL:
        require(not meta.get("disable-model-invocation"), f"{dest}: automatic invocation lost")
        if "agents/openai.yaml" in files:
            policy = yaml.safe_load(files["agents/openai.yaml"][1])
            require(policy.get("policy", {}).get("allow_implicit_invocation", True) is True,
                    f"{dest}: automatic invocation lost")
    elif dest.startswith("global/"):
        policy = yaml.safe_load(files["agents/openai.yaml"][1])
        require(meta.get("disable-model-invocation") is True and
                policy["policy"]["allow_implicit_invocation"] is False, "manual invocation lost")
    isolated = dest.startswith("global/") and not dest.startswith("global/pstack/")
    pstack = pstack_dependencies() if isolated else None
    for path, (_, content) in files.items():
        require(path == "SKILL.md" or not path.endswith("/SKILL.md"), "nested skill")
        if pstack is not None and b"\0" not in content:
            validate_global_refs(path, content.decode(errors="replace"), pstack)
        if not path.endswith(".md"):
            continue
        body = content.decode()
        require(not re.search(r"^(<<<<<<<|>>>>>>>|\|{7}) ", body, re.M), "conflict markers")
        validate_links(dest, path, body, files)
        if dest == "global/tools/test-audit":
            require(not re.search(r"openclaw-testing|\.\./\.\./.*docs/|scripts/check-changed", body),
                    "external audit dependency")
        if dest.startswith("global/pstack/"):
            require("regression-test" not in body, "obsolete tdd alias")
            require("project/pstack" not in body, "obsolete project path")
        if dest == "global/matt/retro" and "writing-for-agents" in body:
            require((SKILLS / "global/matt/writing-for-agents/SKILL.md").is_file(),
                    "missing writing-for-agents")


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
            require(safe_source(source), "unsafe name")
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
            validate(dest, result)
        except Exception as exc:
            base_url = f"https://github.com/{upstream}"
            if entry:
                links = (f"[本地版本](https://github.com/tttnny/my-skills/tree/main/skills/{entry['dest']}) · "
                         f"[上游基线]({base_url}/tree/{entry['base']}/{source}) · "
                         f"[上游差异]({base_url}/compare/{entry['base']}...{head})")
            else:
                links = "新增技能"
            if source in trees and safe_source(source):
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
    names = validate_catalog(config)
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
    validate_catalog(config)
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
