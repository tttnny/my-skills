# my-skills

个人维护的 [Agent Skills](https://agentskills.io) 合集。目录用于分类，安装范围由命令决定。

| 分类 | 技能 |
| --- | --- |
| [project](skills/project/) | [matt](skills/project/matt/)（20 个）、[pstack](skills/project/pstack/)（59 个）、[test-audit](skills/project/test-audit/SKILL.md) |
| [personal](skills/personal/) | [aihot](skills/personal/aihot/SKILL.md)、[storage-analyzer](skills/personal/storage-analyzer/SKILL.md) |
| [global](skills/global/) | [leader](skills/global/leader/SKILL.md)、[bro](skills/global/bro/SKILL.md)、[writing-for-agents](skills/global/writing-for-agents/SKILL.md)、[retro](skills/global/retro/SKILL.md)、[answer-me-with-html](skills/global/answer-me-with-html/SKILL.md) |
| [other](skills/other/) | [clipping-to-note](skills/other/clipping-to-note/SKILL.md) |

## 查看技能

在仓库根目录运行 [skills CLI](https://github.com/vercel-labs/skills)。经 1.11.0 验证，从根目录扫描可发现两个子组。直接扫描 project 时，默认只列出同层的 test-audit，需加 `--full-depth` 才会继续查找子组。

```bash
npx skills add . --list
npx skills add ./skills/project --full-depth --list
npx skills add ./skills/project/matt --list
npx skills add ./skills/project/pstack --list
```

## 安装

[matt 的 `tdd`](skills/project/matt/tdd/SKILL.md) 用于测试驱动开发，[pstack 的 `regression-test`](skills/project/pstack/regression-test/SKILL.md) 用于复现缺陷并验证修复。两者可以同时安装。

```bash
npx skills add tttnny/my-skills --skill tdd regression-test
```

默认安装到当前项目。用 `-g` 跨项目安装，用 `--skill '*'` 选择指定目录中的全部技能。

```bash
npx skills add tttnny/my-skills --skill test-audit
npx skills add https://github.com/tttnny/my-skills/tree/main/skills/global --skill '*' -g
npx skills add tttnny/my-skills --skill clipping-to-note
```

## 管理已安装的技能

```bash
npx skills list
npx skills check
npx skills update
npx skills remove clipping-to-note
```
