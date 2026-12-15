import json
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

    def test_customization(self):
        original = b"name: old\n1\n2\n3\n4\n"
        local = original.replace(b"old", b"custom")
        incoming = original + b"5\n"
        self.assertEqual(sync.merge_text(original, local, incoming, self.folder, "a"),
                         local + b"5\n")

    def test_model_conflict(self):
        with patch("sync.urllib.request.urlopen") as api, patch.dict(sync.os.environ, GH_TOKEN="mock"):
            response = api.return_value.__enter__.return_value
            def run(selection):
                response.read.return_value = json.dumps({"choices": [{"finish_reason": "stop",
                    "message": {"content": json.dumps({"keep": selection})}}]})
                return sync.merge_text(b"a\n", b"b\n", b"a2\nc\n", self.folder, "a")
            self.assertEqual(run([0, 2]), b"b\nc\n")
            with self.assertRaises(ValueError):
                run([1, 2])

    def test_delete_conflict(self):
        with self.assertRaises(ValueError):
            sync.merge({"file": (420, b"old")}, {"file": (420, b"edit")}, {}, self.folder)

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
        def plan():
            issues = []
            with patch.object(sync, "SKILLS", self.folder / "local"):
                result = list(sync.plan(client, config, self.folder, set(), issues))
            self.assertEqual(issues, [])
            return result
        target, _, files = plan()[0]
        target.mkdir(parents=True)
        (target / "SKILL.md").write_bytes(files["SKILL.md"][1])
        self.assertEqual(plan(), [])
        commit("one\n/tdd\n")
        self.assertTrue(plan()[0][2]["SKILL.md"][1].endswith(b"/regression-test\n"))


if __name__ == "__main__":
    (sync.ROOT / "tmp").mkdir(exist_ok=True)
    unittest.main()
