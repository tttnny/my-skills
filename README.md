# my-skills

[仓库设计与维护约定](AGENTS.md)

[Global](skills/global/) 按来源和用途分组，包含完整的 Pstack。全局安装一次即可跨项目使用。日常任务无需启动复杂流程。

| 目录 | 用途 |
| --- | --- |
| [matt](skills/global/matt/) | 需求澄清、决策地图、工单、审查和交接 |
| [pstack](skills/global/pstack/) | 代码理解、工程实施与验证，全部手动触发 |
| [ajiang](skills/global/ajiang/) | 排障、Git 操作、消融实验与团队编排 |
| [tools](skills/global/tools/) | HTML 答复、测试审计、知识收尾和磁盘分析 |

## 安装

在仓库根目录使用 [skills CLI](https://github.com/vercel-labs/skills) 列出技能并安装本地工作区的 Global。

```bash
npx skills add . --list
npx skills add ./skills/global --skill '*' -g
```

也可只安装需要的分组。例如，单独安装 Pstack 时，在仓库根目录运行以下命令。已安装整个 Global 时无需重复安装。

```bash
npx skills add ./skills/global/pstack --skill '*' -g
```

以下命令安装 GitHub 上的 `main` 版本。要验证尚未推送的改动，请用上面的本地命令。

```bash
npx skills add https://github.com/tttnny/my-skills/tree/main/skills/global --skill '*' -g
```

[personal/aihot](skills/personal/aihot/SKILL.md) 与 [other/clipping-to-note](skills/other/clipping-to-note/SKILL.md) 可按需单独选择。

### 从旧版迁移

用 `npx skills list -g` 和 `npx skills list` 检查来源并备份本地定制。旧版安装使用的路径已经改变，请刷新 Global，核对全局技能后再清理项目里的重复副本。旧 Matt 的 `tdd` 和 Pstack 的 `regression-test` 已由 Pstack 的 `tdd` 替代。仓库更新不会自动清理已有安装。

## 使用

### 日常任务

建议按整组安装，保留组内引用。Global 仅以下三项允许自动匹配，其余由用户启动或供同组流程读取。

| 自动技能 | 使用条件 |
| --- | --- |
| writing-for-agents | 编辑技能或代理指导文件 |
| answer-me-with-html | 适合用 HTML 展示的复杂解释 |
| ajiang-git-commit-pr | 用户明确要求的独立提交、推送或 PR 操作 |

- 阅读代码可用 `/how`、`/why`、`/teach`。恢复上下文用 `/recall`，简化表达用 `/bro`、`/unslop`，复述目标用 `/in-your-own-words`。
- 独立排障用 `/ajiang-debug`。手动审查可用 `/code-review`、`/test-audit`。消融实验用 `/ajiang-ablation`，独立团队编排用 `/ajiang-agent-team-orchestrator`。同一任务由一个流程负责调度。
- 跨会话交接用 `/handoff`，生成人工配置向导用 `/wizard`。
- 按需用 `/to-spec` 发布规格、`/to-tickets` 拆分实施工单、`/triage` 分诊。已有项目缺少分诊标签映射时，重新运行 `/setup-matt-pocock-skills`。Wayfinder 地图和决策工单单独管理。
- 另有 `/retro`、`/neat-freak` 和 `/storage-analyzer`，分别用于会话复盘、知识收尾和磁盘分析。

### 复杂任务

- **澄清需求**　`/grill-me` 逐题追问。已有资料不足且外部事实影响决策时，它会主动使用 `research`。需要验证原型时手动使用 `/prototype`。
- **跨会话规划**　`/wayfinder` 用 GitHub Issues 管理地图和决策工单，按类型调研或验证原型。首次使用可用 `/setup-matt-pocock-skills` 配置工单系统，另行检查 `wayfinder:map`、`wayfinder:research`、`wayfinder:prototype`、`wayfinder:grilling`、`wayfinder:task` 五个标签。写入 GitHub 和推送分支需相应授权。
- **实施和验证**　需求明确后，用 `/poteto-mode` 提供目标、范围、已有决策、证据和验收条件。用 `/poteto-help` 查询流程，按需用 `/setup-pstack` 配置模型。

## 校验

需要 Git、Python 和 PyYAML。变更目录后先重新生成[安装分组](.claude-plugin/marketplace.json)，再运行测试。

```bash
python3 -B scripts/marketplace.py
python3 -B scripts/test_sync.py
```

测试检查名称、同步目标、调用权限、已知跨组依赖、Markdown 链接和锚点。自然语言中的调用指令仍需人工复核。

## 上游同步

[Sync upstream skills](https://github.com/tttnny/my-skills/actions/workflows/sync-skills.yml) 计划于每天北京时间 04:23 检查，也可以在 Actions 页面手动运行。上游默认分支有相关变化时，工作流将通过校验的更新直接提交到 `main`。

| 上游 | 收录范围 |
| --- | --- |
| [backnotprop/pstack](https://github.com/backnotprop/pstack) | 跟踪 `skills/`，新增技能放入 `global/pstack`。沿用上游名称，需通过手动调用校验 |
| [KKKKhazix/khazix-skills](https://github.com/KKKKhazix/khazix-skills) | aihot、storage-analyzer、neat-freak |
| [openclaw/openclaw](https://github.com/openclaw/openclaw) | global/tools/test-audit |
| [NanmiCoder/ajiang-vibe-coding-skills](https://github.com/NanmiCoder/ajiang-vibe-coding-skills) | 仅同步 Global 中的消融实验、团队编排、排障和 Git 四项 |
| [QingYunA/answer-me-with-html](https://github.com/QingYunA/answer-me-with-html) | answer-me-with-html |

[Matt 技能](skills/global/matt/) 和 `clipping-to-note` 由本仓库独立维护，不参与上游同步。

[upstreams.json](upstreams.json) 仅记录参与同步的技能及其来源、目标目录和基线。[同步脚本](scripts/sync.py) 用基线、工作区和上游版本做三方合并。Actions 检出远端 `main`，本地定制需推送后才参与定时同步。只有通过校验的技能才更新基线。上游删除整个技能、名称冲突或校验失败时，工作流保留原技能并在日志中列出 `Pending`，其他技能照常提交。同步不会执行上游脚本。

### 冲突审查

若只有 `Report unresolved updates` 失败，通过校验的更新已完成发布步骤。先检查远端 `main`，再打开 **Summary → 待人工审查**，对照本地版本、上游基线和最新版本，手动合并需要的改动。工作流不会调用模型或自动选边。

若已完整审查某个上游版本，将该技能在 `upstreams.json` 中的 `base` 更新为已审查的上游提交 SHA，`tree` 更新为该提交中对应技能目录的 Git 树 SHA。可在上游仓库用 `git rev-parse <提交>:<上游技能目录>` 获取。将技能修改和基线一起提交。未解决的技能保留旧基线，下一次运行会重试。
