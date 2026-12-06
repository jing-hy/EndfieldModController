---
name: emc-refactor
description: 开始或结束一个模块重构时用（v2 重构期临时技能）：维护「重构表 + issue 看板」双轨（一张卡 = 一个对象）、守重构完成判据、按纯移动与行为改动分开提交。v2 合回 main 后删掉本技能。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 模块重构（v2 期临时）

## 看板与表（双轨，必须一致）

- 表：`docs/dev/refactor-v2.md`（一行一个对象）；看板：GitHub Issues，**一张卡 = 表里一个对象**。
- 卡标题带前缀：`backend: 文件名` / `frontend: 页面名` / `doc: 文档名` / `meta: 收尾项`；label：`refactor` + `status:todo|doing|done`。
- 列表：`https://github.com/jing-hy/EndfieldModController/issues?q=label%3Arefactor`
- **全局只允许一个 `doing`**；动表就动 label，动 label 就动表。

## 开工

1. 读表确认目标是 `todo`，再在卡上确认同一对象；**同一时间只允许一个 `doing`**。
2. 表里该行改 `doing`；卡 label 由 `status:todo` 换成 `status:doing`。
3. 先统计引用面（`grep` 调用方）、结构树缺口、成环点，再动手。

## 收工（按「重构完成判据」判，缺一不可）

1. **分层单向**：编排只调领域，领域只调端口，接口不反向调领域；
2. **编排唯一**：这个流程的顺序只写在一处（不再有第二份编排）；
3. **领域不摸 OS**：领域模块里没有 `open / subprocess / winreg`；
4. **端口由领域定**：接口层实现领域声明的 `Protocol`，组合根注入；
5. **边界有测试**：AST 测试钉住三条红线（见 `emc-feature-dev` §1）。

- 五条全过 ⇒ 表里填 `done` + 证据；卡 label 换 `status:done` 并留言证据；关掉卡。
- 只过一部分 ⇒ 保持 `doing`（**不许虚报 done**）；把差哪条写进卡。
- **拆包完成不算完成**：结构搬迁 + 守护测试只说明骨架搬出去了。
- 表与卡状态不一致时，先停下来对齐，别接着做下一个。

## 边界

- 纯移动与行为改动分开提交；每个 commit 中间态要能独立跑绿。
- **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
- 只做这张卡的范围，不顺手扩到别的卡（要扩大先问）。
- 启动链里「必须排在 X 之后」的顺序注释**原样搬走**，不重排（排错会复现「面板能开、按键全不生效」）。
- 用延迟 import / 反射绕环 = 没分层；正确做法是调归属或合模块。

## 结束时（v2 合回 main 后）

删本技能、从 `AGENTS.md` 路由表与 `CLAUDE.md` 表里移除，`refactor-v2.md` 归档保留。
