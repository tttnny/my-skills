---
name: setup-matt-pocock-skills
description: "为本仓库配置工程技能：设置 GitHub Issues、triage 标签和文档布局。在首次使用其他工程技能之前运行一次。"
disable-model-invocation: true
---

# 配置 Matt Pocock 的技能

搭建工程技能所预设的每仓库配置：

- **工单跟踪系统**：工单存放在仓库的 GitHub Issues 中（使用 `gh` CLI）
- **triage 标签**：五个标准 triage 角色所使用的字符串

这是一个由提示驱动的技能，不是确定性的脚本。先探索，呈现你发现的内容，与用户确认，然后再写入。

## 流程

### 1. 探索

查看当前仓库以了解其初始状态。阅读一切存在的东西，不要假设：

- `git remote -v` 和 `.git/config`：这是一个 GitHub 仓库吗？是哪一个？
- 仓库根目录的 `AGENTS.md` 和 `CLAUDE.md`：两者是否存在？其中是否已有 `## Agent skills` 小节？
- `docs/agents/`：这个技能之前的输出是否已经存在？
- `triage` 技能是否已安装？（与本技能同级的 `triage` 技能文件夹，或你可用技能中的 `triage`。）这决定 Section B 是否运行。

### 2. 呈现发现并询问

总结已有的和缺失的内容。然后按顺序处理各节。一节一个回答，再进入下一节。

每节都以推荐的答案开头，这样用户一句话就能接受。只有当选择确实存在分支时才给一行说明；当探索已经确定了答案时，就完全跳过该节（未安装 `triage` 时跳过 Section B）。

**Section A：工单跟踪系统。**

> 说明："工单跟踪系统"是本仓库工单存放的地方。像 `to-tickets`、`triage` 和 `to-spec` 这样的技能会读取和写入它。

把 GitHub Issues 记录在 `docs/agents/issue-tracker.md` 中。GitHub 模板带有一个"将 PR 作为请求入口"的标志，默认**关闭**。保持关闭：希望把外部 PR 放入 triage 队列的用户可以稍后在该文件中翻转这个标志。

GitHub Issues 需要一个可访问的仓库。当没有 `git remote` 指向该主机时，先向用户索取仓库 URL 并配置好（必要时 `git init`，然后 `git remote add origin <url>`），再继续。当在此目录内运行 `gh repo view` 能打印出项目时即完成；如果不能，就停下来告诉用户缺少什么。

**Section B：triage 标签词汇表。** 如果 `triage` 技能未安装（探索阶段已经告诉你），就完全跳过本节，因为未安装的技能不需要标签。

如果已安装，只问一个问题：

> 你想保留默认的 triage 标签吗？（推荐：**是**）

默认值是五个标准角色，每个标签字符串与其名称相同：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。选**是**时，原样写入。只有用户说不时（通常是因为他们的跟踪系统已经用了其他名称，例如用 `bug:triage` 代替 `needs-triage`），才收集覆盖值，让 `triage` 使用现有标签，而不是创建重复标签。

### 3. 确认并编辑

向用户展示以下内容的草稿：

- 要添加到正在编辑的 `CLAUDE.md` / `AGENTS.md` 中的 `## Agent skills` 区块（选择规则见第 4 步）
- `docs/agents/issue-tracker.md` 和 `docs/agents/triage-labels.md` 的内容（最后一个仅在 `triage` 已安装时）

让他们在写入前先编辑。

### 4. 写入

**选择要编辑的文件：**

- 如果 `CLAUDE.md` 存在，编辑它。
- 否则如果 `AGENTS.md` 存在，编辑它。
- 如果两者都不存在，询问用户要创建哪一个；不要替他们选择。

当 `CLAUDE.md` 已存在时，绝不要创建 `AGENTS.md`（反之亦然）；始终编辑已经存在的那个。

如果所选文件中已有 `## Agent skills` 区块，就就地更新其内容，而不是追加一个重复的。不要覆盖用户对周边小节的编辑。

该区块：

```markdown
## Agent skills

### Issue tracker

[one-line summary of where issues are tracked]. See `docs/agents/issue-tracker.md`.

### Triage labels

[one-line summary of the label vocabulary]. See `docs/agents/triage-labels.md`.
```

只有在 `triage` 已安装且 Section B 执行过时，才包含 `### Triage labels` 子区块并写入 `docs/agents/triage-labels.md`。否则两者都省略。

当 Section B 执行时，为跟踪系统缺少的每个已配置标签创建它（`gh label create`）。

然后以本技能文件夹中的种子模板为起点，写入文档文件：

- [issue-tracker-github.md](./issue-tracker-github.md)：GitHub 工单跟踪系统
- [triage-labels.md](./triage-labels.md)：标签映射（仅在 `triage` 已安装时）

### 5. 完成

告诉用户配置已完成。说明他们以后可以直接编辑 `docs/agents/*.md`；只有在想从头重来时，才需要重新运行本技能。
