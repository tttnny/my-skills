# my-skills

个人维护的 [Agent Skills](https://agentskills.io) 合集。目录用于分类，安装范围由命令决定。

| 分类 | 技能 |
| --- | --- |
| [project](skills/project/) | [matt](skills/project/matt/)、[pstack](skills/project/pstack/)、[test-audit](skills/project/test-audit/SKILL.md) |
| [personal](skills/personal/) | [aihot](skills/personal/aihot/SKILL.md) |
| [global](skills/global/) | [storage-analyzer](skills/global/storage-analyzer/SKILL.md)、[leader](skills/global/leader/SKILL.md)、[neat-freak](skills/global/neat-freak/SKILL.md)、[code-review](skills/global/code-review/SKILL.md)、[bro](skills/global/bro/SKILL.md)、[writing-for-agents](skills/global/writing-for-agents/SKILL.md)、[retro](skills/global/retro/SKILL.md)、[answer-me-with-html](skills/global/answer-me-with-html/SKILL.md) |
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

运行以下命令可按组选择技能。用左右方向键折叠或展开分组，光标停在组名时按空格可整组选中，按回车确认。选择器只显示一级分组，`project/matt` 和 `project/pstack` 分别显示为 **Project Matt** 和 **Project Pstack**。

```bash
npx skills add tttnny/my-skills
```

每日同步会根据 `skills/` 下的实际目录重新生成 [分组配置](.claude-plugin/marketplace.json)。手动增删或移动技能后，可在仓库根目录运行 `python3 scripts/marketplace.py` 立即更新配置。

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

## 上游同步

[Sync upstream skills](https://github.com/tttnny/my-skills/actions/workflows/sync-skills.yml) 每天北京时间 04:23 检查一次，也可以在 Actions 页面手动运行。上游默认分支有相关变化时，工作流将通过校验的更新直接提交到 `main`。

| 上游 | 收录范围 |
| --- | --- |
| [tttnny/matt-skills-lynn](https://github.com/tttnny/matt-skills-lynn) | 跟踪 `skills/`，新增技能放入 `project/matt`。保留 `global` 下的 writing-for-agents、retro、code-review |
| [backnotprop/pstack](https://github.com/backnotprop/pstack) | 跟踪 `skills/`，新增技能放入 `project/pstack`。保留 `global/bro`，上游 tdd 映射到 regression-test |
| [KKKKhazix/khazix-skills](https://github.com/KKKKhazix/khazix-skills) | aihot、storage-analyzer、leader、neat-freak |
| [openclaw/openclaw](https://github.com/openclaw/openclaw) | test-audit |
| [QingYunA/answer-me-with-html](https://github.com/QingYunA/answer-me-with-html) | answer-me-with-html |

`clipping-to-note` 由本仓库独立维护。可直接编辑已收录的技能。请将定制提交到 `main`，同步时才会参与合并。

[upstreams.json](upstreams.json) 记录每个技能的上游路径、本地目录、基线提交和目录哈希。[同步脚本](scripts/sync.py) 用基线、本仓库版本和上游最新版本做三方合并。只有通过校验的技能才更新基线。上游删除整个技能、名称冲突或校验失败时，工作流保留原技能并在日志中列出 `Pending`，其他技能照常提交。同步不会执行上游脚本。

### 冲突审查

打开失败运行的 **Summary → 待人工审查**，对照本地版本、上游基线和最新版本，手动合并需要的改动。工作流不会调用模型或自动选边。

若已完整审查某个上游版本，将该技能在 `upstreams.json` 中的 `base` 更新为已审查的上游提交 SHA，`tree` 更新为该提交中对应技能目录的 Git 树 SHA。可在上游仓库用 `git rev-parse <提交>:<上游技能目录>` 获取。将技能修改和基线一起提交。未解决的技能保留旧基线，下一次运行会重试。
