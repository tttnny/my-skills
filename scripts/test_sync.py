import json
import marketplace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=sync.ROOT / "tmp")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_marketplace(self):
        def add(path):
            folder = self.folder / "skills" / path
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "SKILL.md").touch()

        def groups():
            marketplace.generate(self.folder)
            data = json.loads((self.folder / ".claude-plugin/marketplace.json").read_text())
            return {p["name"]: [p["source"] + path[1:] for path in p["skills"]]
                    for p in data["plugins"]}

        add("global/matt/b")
        add("global/pstack/c")
        add("global/tools/d")
        add("personal/a")
        self.assertEqual(groups(), {"global-matt": ["./skills/global/matt/b"],
                                    "global-pstack": ["./skills/global/pstack/c"],
                                    "global-tools": ["./skills/global/tools/d"],
                                    "personal": ["./skills/personal/a"]})

    def test_customization(self):
        original = b"name: old\n1\n2\n3\n4\n"
        local = original.replace(b"old", b"custom")
        incoming = original + b"5\n"
        self.assertEqual(sync.merge_text(original, local, incoming, self.folder, "a"),
                         local + b"5\n")

    def test_conflict(self):
        with self.assertRaisesRegex(ValueError, "manual review"):
            sync.merge_text(b"a\n", b"b\n", b"c\n", self.folder, "a")

    def test_delete_conflict(self):
        with self.assertRaises(ValueError):
            sync.merge({"file": (420, b"old")}, {"file": (420, b"edit")}, {}, self.folder)

    def test_policies(self):
        config = json.loads(sync.LOCK.read_text())
        sync.validate_catalog(config)
        for p in sync.SKILLS.rglob("SKILL.md"):
            dest = p.parent.relative_to(sync.SKILLS).as_posix()
            if not dest.startswith("global/") or p.parent.name in sync.AUTO_GLOBAL:
                continue
            files = sync.local_files(sync.SKILLS / dest)
            sync.validate(dest, files)
            del files["agents/openai.yaml"]
            with self.assertRaises((ValueError, KeyError)):
                sync.validate(dest, files)

    def test_global_isolation(self):
        files = sync.local_files(sync.SKILLS / "global/matt/handoff")
        sync.validate("global/matt/handoff", {**files, "notes.md": (420, b"[link](https://example.org/docs/arena)")})
        for ref in ("请执行 swarm 进行并行调度", 'Run the skill named "architect".', "**poteto-mode**", "/swarm", "/how", "../tdd/SKILL.md", "pstack-models.md",
                    "[missing](../missing/SKILL.md)", "use the `architect` skill"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                sync.validate("global/matt/handoff", {**files, "notes.md": (420, ref.encode())})
        with self.assertRaisesRegex(ValueError, "external audit"):
            sync.validate("global/tools/test-audit", {
                **sync.local_files(sync.SKILLS / "global/tools/test-audit"),
                "references/check.md": (420, b"openclaw-testing")})

    def test_global_skill_links(self):
        for caller, helpers in {
            "pstack/teach": ["how", "why", "unslop"], "pstack/ketchup": ["bro"],
            "matt/grill-me": ["grilling"], "matt/triage": ["grilling"],
            "matt/wayfinder": ["research", "prototype", "grilling"],
        }.items():
            text = (sync.SKILLS / "global" / caller / "SKILL.md").read_text()
            for helper in helpers:
                self.assertIn(f"../{helper}/SKILL.md", text)
        retro = sync.SKILLS / "global/matt/retro"
        self.assertIn("writing-for-agents", (retro / "SKILL.md").read_text())

    def test_installed_pstack_links(self):
        dest = "global/pstack/poteto-help"
        files = sync.local_files(sync.SKILLS / dest)
        for ref in ("../../README.md", "../../docs/guide/01-setup.md",
                    "../handoff/SKILL.md", "../poteto-mode/playbooks/missing.md"):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "unresolved installed"):
                sync.validate(dest, {**files, "new.md": (420, f"[doc]({ref})".encode())})

    def test_installed_anchors(self):
        dest = "global/matt/wayfinder"
        files = sync.local_files(sync.SKILLS / dest)
        files["example.md"] = (420, "## 小节\n~~~md\n## Fake\n[x](missing.md)\n~~~".encode())
        valid = "[a](#小节) [b](SKILL.md#工单类型) [c](../retro/SKILL.md#步骤)"
        sync.validate_links(dest, "example.md", valid, files)
        for ref in ("#fake", "#ticket-types", "SKILL.md#work-through-the-map",
                    "../retro/SKILL.md#missing"):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "missing heading"):
                sync.validate_links(dest, "example.md", f"[link]({ref})", files)

    def test_groups(self):
        config = json.loads(sync.LOCK.read_text())
        ajiang = config["NanmiCoder/ajiang-vibe-coding-skills"]
        self.assertNotIn("discover", ajiang)
        self.assertTrue(all(e["dest"].startswith("global/ajiang/") for e in ajiang["skills"].values()))
        self.assertTrue((sync.SKILLS / "global/matt/grill-me/SKILL.md").is_file())
        for upstream in config.values():
            self.assertFalse(any(e["dest"].startswith("global/matt/") for e in upstream["skills"].values()))
            self.assertNotEqual(upstream.get("discover"), "global/matt")
        for name in ("handoff", "to-spec", "to-tickets", "triage", "wizard", "ajiang-debug", "ajiang-agent-team-orchestrator"):
            with self.subTest(name=name):
                self.assertNotIn(name, sync.AUTO_GLOBAL)
                group = "ajiang" if name.startswith("ajiang-") else "matt"
                self.assertTrue((sync.SKILLS / "global" / group / name / "SKILL.md").is_file())
        pstack = config["backnotprop/pstack"]["skills"]
        self.assertEqual(config["backnotprop/pstack"]["discover"], "global/pstack")
        for src, entry in pstack.items():
            self.assertEqual(entry["dest"], "global/pstack/" + Path(src).name)
        self.assertEqual(config["openclaw/openclaw"]["skills"][".agents/skills/test-audit"]["dest"],
                         "global/tools/test-audit")

    def test_safe_source(self):
        for valid in ("skills/demo", ".agents/skills/test-audit", "a/b.c/d"):
            self.assertTrue(sync.safe_source(valid), valid)
        for invalid in (".", "..", "../demo", "a/../b", ".git/hooks", ".github/workflows",
                        "a//b", "/a/b", "a/b/", "a/..b", "a/b.", "a/b c"):
            self.assertFalse(sync.safe_source(invalid), invalid)

    def test_global_update_with_pstack_dependency_is_held(self):
        target = sync.SKILLS / "global/matt/handoff"
        files = sync.local_files(target)
        incoming = dict(files)
        incoming["SKILL.md"] = (420, files["SKILL.md"][1] + b"Use **poteto-mode**.\n")
        entry = {"base": "base", "dest": "global/matt/handoff", "tree": "old"}
        config = {"skills": {"skills/handoff": entry.copy()}}
        issues = []
        with patch.object(sync, "fetch", return_value="head"), \
             patch.object(sync, "git", side_effect=[b"040000 tree new\tskills/handoff\0", b"old"]), \
             patch.object(sync, "snapshot", side_effect=[files, incoming]):
            self.assertEqual(list(sync.plan(None, config, self.folder, set(), issues, "test/repo")), [])
        self.assertIn("poteto-mode", issues[0][1])
        self.assertEqual(config["skills"]["skills/handoff"], entry)

    def test_dotdir_upstream(self):
        repo = self.folder / "upstream-dot"
        src = repo / ".agents/skills/demo"
        src.mkdir(parents=True)
        git = lambda *args: sync.git(repo, *args)
        git("init", "-q")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        (src / "SKILL.md").write_text("---\nname: demo\ndescription: sample\n---\none\n")
        git("add", ".")
        git("commit", "-qm", "init")
        base_rev = git("rev-parse", "HEAD").decode().strip()
        base_tree = git("rev-parse", "HEAD:.agents/skills/demo").decode().strip()

        local_target = self.folder / "checkout/project/demo"
        local_target.mkdir(parents=True)
        (local_target / "SKILL.md").write_text("---\nname: demo\ndescription: sample\n---\none\n")

        (src / "SKILL.md").write_text("---\nname: demo\ndescription: sample\n---\ntwo\n")
        git("add", ".")
        git("commit", "-qm", "update")

        client = self.folder / "client-dot"
        client.mkdir()
        sync.git(client, "init", "-q")
        sync.git(client, "remote", "add", "origin", repo.as_uri())
        git("config", "uploadpack.allowFilter", "true")
        git("config", "uploadpack.allowAnySHA1InWant", "true")

        config = {
            "skills": {
                ".agents/skills/demo": {
                    "base": base_rev,
                    "dest": "project/demo",
                    "tree": base_tree,
                }
            }
        }
        issues = []
        with patch.object(sync, "SKILLS", self.folder / "checkout"):
            result = list(sync.plan(client, config, self.folder, set(), issues, "test/repo"))
        self.assertEqual(issues, [])
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0][2]["SKILL.md"][1].endswith(b"two\n"))

    def test_upstream(self):
        repo = self.folder / "upstream"
        src = repo / "skills/demo"
        src.mkdir(parents=True)
        git = lambda *args: sync.git(repo, *args)
        git("init", "-q")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        (src / "agents").mkdir()
        (src / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")

        def commit(value):
            (src / "SKILL.md").write_text("---\nname: demo\ndescription: sample\ndisable-model-invocation: true\n---\n" + value)
            git("add", ".")
            git("commit", "-qm", "sample")
        commit("one\n")
        client = self.folder / "client"
        client.mkdir()
        sync.git(client, "init", "-q")
        sync.git(client, "remote", "add", "origin", repo.as_uri())
        git("config", "uploadpack.allowFilter", "true")
        git("config", "uploadpack.allowAnySHA1InWant", "true")
        config = {"discover": "global/pstack", "skills": {}}
        def plan(pending=False):
            issues = []
            with patch.object(sync, "SKILLS", self.folder / "checkout"):
                result = list(sync.plan(client, config, self.folder, set(), issues, "test/repo"))
            if pending:
                self.assertIn("manual review", issues[0][1])
                self.assertIn("compare/", issues[0][2])
            else:
                self.assertEqual(issues, [])
            return result
        target, _, files = plan()[0]
        (target / "agents").mkdir(parents=True)
        (target / "agents/openai.yaml").write_bytes(files["agents/openai.yaml"][1])
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1])
        self.assertEqual(plan(), [])
        commit("one\n/tdd\n")
        baseline = config["skills"]["skills/demo"].copy()
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1] + b"mine\n")
        self.assertEqual(plan(pending=True), [])
        self.assertEqual(config["skills"]["skills/demo"], baseline)
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1])
        self.assertTrue(plan()[0][2]["SKILL.md"][1].endswith(b"/tdd\n"))


if __name__ == "__main__":
    (sync.ROOT / "tmp").mkdir(exist_ok=True)
    unittest.main()
