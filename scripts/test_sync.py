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

        add("project/a")
        add("project/matt/b")
        self.assertEqual(groups(), {"project": ["./skills/project/a"],
                                    "project-matt": ["./skills/project/matt/b"]})
        add("project/pstack/c")
        add("global/d")
        (self.folder / "skills/project/a").rename(self.folder / "skills/global/a")
        self.assertEqual(groups(), {"global": ["./skills/global/a", "./skills/global/d"],
                                    "project-matt": ["./skills/project/matt/b"],
                                    "project-pstack": ["./skills/project/pstack/c"]})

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

    def test_review_without_setup(self):
        dest = "global/code-review"
        files = sync.local_files(sync.SKILLS / dest)
        sync.validate(dest, files)
        mode, text = files["SKILL.md"]
        files["SKILL.md"] = mode, text + b"Run /setup-matt-pocock-skills first."
        with self.assertRaisesRegex(ValueError, "code-review"):
            sync.validate(dest, files)

    def test_policies(self):
        for dest in sync.MANUAL:
            files = sync.local_files(sync.SKILLS / dest)
            sync.validate(dest, files)
            del files["agents/openai.yaml"]
            with self.assertRaises((ValueError, KeyError)):
                sync.validate(dest, files)

    def test_upstream(self):
        repo = self.folder / "upstream"
        src = repo / "skills/demo"
        src.mkdir(parents=True)
        git = lambda *args: sync.git(repo, *args)
        git("init", "-q")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        def commit(value):
            (src / "SKILL.md").write_text("---\nname: demo\ndescription: sample\n---\n" + value)
            git("add", ".")
            git("commit", "-qm", "sample")
        commit("one\n")
        client = self.folder / "client"
        client.mkdir()
        sync.git(client, "init", "-q")
        sync.git(client, "remote", "add", "origin", repo.as_uri())
        git("config", "uploadpack.allowFilter", "true")
        git("config", "uploadpack.allowAnySHA1InWant", "true")
        config = {"discover": "project/pstack", "skills": {}}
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
        target.mkdir(parents=True)
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1])
        self.assertEqual(plan(), [])
        commit("one\n/tdd\n")
        baseline = config["skills"]["skills/demo"].copy()
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1] + b"mine\n")
        self.assertEqual(plan(pending=True), [])
        self.assertEqual(config["skills"]["skills/demo"], baseline)
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1])
        self.assertTrue(plan()[0][2]["SKILL.md"][1].endswith(b"/regression-test\n"))


if __name__ == "__main__":
    (sync.ROOT / "tmp").mkdir(exist_ok=True)
    unittest.main()
