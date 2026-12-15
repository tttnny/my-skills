"""Build the skills CLI selector groups from the installed directory layout."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(root):
    groups = {}
    skills = root / "skills"
    for manifest in sorted(skills.rglob("SKILL.md")):
        directory = manifest.parent.relative_to(skills)
        if len(directory.parts) < 2:
            raise ValueError(f"Missing skill group for {manifest}")
        group = directory.parent
        groups.setdefault(group, []).append("./" + directory.name)

    plugins = [
        {"name": "-".join(group.parts), "source": "./skills/" + group.as_posix(),
         "skills": sorted(paths)}
        for group, paths in sorted(groups.items())
    ]
    if not plugins or len({p["name"] for p in plugins}) != len(plugins):
        raise ValueError("Missing or ambiguous marketplace groups")
    data = {"name": "my-skills", "owner": {"name": "tttnny"}, "plugins": plugins}
    target = root / ".claude-plugin/marketplace.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for plugin in plugins:
        print(plugin["name"], len(plugin["skills"]))


if __name__ == "__main__":
    generate(ROOT)
