---
name: emc-refactor
description: 开始或结束一个模块重构时用（v2 重构期临时技能）：更新重构表与 GitHub 看板、守四条完成判据、按纯移动与行为改动分开提交。v2 合回 main 后删掉本技能。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 模块重构（v2 期临时）

## 开工

1. 读 `docs/dev/refactor-v2.md`，确认目标是 `todo`；**同一时间只允许一个 `doing`**。
2. 把该行改 `doing`，对应 issue 的 label 从 `status/todo` 换成 `status/doing`。
3. 先统计引用面（`grep` 调用方）、结构树缺口、成环点，再动手。

## 收工（四条判据缺一不可）

1. 结构树 `source` 指向独立文件；2. 有守护测试；3. 门面导出快照绿；4. 有 `refactor:` 提交。

- 四条全过 ⇒ 表里填 `done` + 证据，issue label 换 `status/done` 并留言证据。
- 只过一部分 ⇒ 保持 `doing`（**不许虚报 done**）；把差哪条写进 issue。

## 边界

- 纯移动与行为改动分开提交；每个 commit 中间态要能独立跑绿。
- **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
- 只做被批准的那一档（B 档不顺手做 C 档）；要扩大范围先问。
- 启动链里「必须排在 X 之后」的顺序注释**原样搬走**，不重排（排错会复现「面板能开、按键全不生效」）。
- 用延迟 import / 反射绕环 = 没分层；正确做法是调归属或合模块。

## 结束时（v2 合回 main 后）

删本技能、从 `AGENTS.md` 路由表与 `CLAUDE.md` 表里移除，`refactor-v2.md` 归档保留。
