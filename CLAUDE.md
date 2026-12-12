<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# AGENTS.md

本仓库给 AI 助手的说明是 **[AGENTS.md](AGENTS.md)** —— 请读那一份。

它讲四件事：**三条判断原则**（理解维护者意图 / 假设用户什么都不会 / 把问题解决掉）、**三条硬边界**、
当前基线、**按任务去哪**（skill 与 CONTRIBUTING 的路由表）。

- 维护者清单（提交前必读）：[CONTRIBUTING.md](CONTRIBUTING.md)
- 手测清单：[TESTING.md](TESTING.md)
- 使用者说明：[README.md](README.md)

## 本项目自带的技能（skill）

放在 [.agents/skills/](.agents/skills/)，任何支持 skill 的客户端都可以直接读：

| skill | 什么时候用 |
| --- | --- |
| [emc-release-ops](.agents/skills/emc-release-ops/SKILL.md) | 对外动作：推送分支、公告/预警、发布说明与 README、发布链路、合回 main；**对外文字怎么写**（按功能、不写机制、≤60 行） |
| [emc-triage](.agents/skills/emc-triage/SKILL.md) | 用户拿诊断包/日志报故障时的排查路线 |
| [emc-refactor](.agents/skills/emc-refactor/SKILL.md) | 开始/结束一个模块重构（v2 期临时）：强制整洁架构与模块单一职责、更新重构表与看板、守完成判据 |
| [emc-feature-dev](.agents/skills/emc-feature-dev/SKILL.md) | 功能编写：分层（编排→领域→接口）、模块单一职责、拆包重构、测试与收尾、受管组件落点 |

> ⚠️ 这里**故意不做符号链接**（`deepseek-harness` 那类是 `CLAUDE.md → AGENTS.md`）。
> 本项目在 Windows 上开发与发布，git 符号链接要 `core.symlinks` + 管理员权限才能正常 checkout，
> 对普通用户太脆 —— 所以用"一行指路"代替，内容只维护一份（`AGENTS.md`）。
