# my-skills

个人维护的 [Agent Skills](https://agentskills.io) 合集，按用途分为两类。

| 分类 | 技能 |
| --- | --- |
| [Project](skills/Project/) | 暂无 |
| [Other](skills/Other/) | [clipping-to-note](skills/Other/clipping-to-note/SKILL.md) 把本地网页剪藏提炼为中文笔记 |

## 安装

使用 [skills CLI](https://github.com/vercel-labs/skills)。先列出 Other 类中的技能：

```bash
npx skills add https://github.com/tttnny/my-skills/tree/main/skills/Other --list
```

安装 Other 类的全部技能：

```bash
npx skills add https://github.com/tttnny/my-skills/tree/main/skills/Other --skill '*'
```

只安装其中一个技能：

```bash
npx skills add https://github.com/tttnny/my-skills/tree/main/skills/Other --skill clipping-to-note
```

默认安装到当前项目。需要跨项目使用时，加上 `-g`。Project 类添加首个技能后，将命令中的 `Other` 换成 `Project` 即可；单项安装时使用对应 `SKILL.md` 中的 `name`。

## 管理已安装的技能

```bash
npx skills list
npx skills check
npx skills update
npx skills remove clipping-to-note
```
