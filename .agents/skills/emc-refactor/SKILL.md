---
name: emc-refactor
description: 开始或结束一个模块重构时用（v2 重构期临时技能）：维护「重构表 + issue 看板」双轨（一张卡 = 一个对象）、守重构完成判据、按纯移动与行为改动分开提交。v2 合回 main 后删掉本技能。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 模块重构（v2 期临时）

## 看板与表（双轨，必须一致）

- 表：`docs/dev/refactor-v2.md`（一行一个对象）；看板：GitHub Issues，**一张卡 = 表里一个对象**。
- 卡标题带前缀：`backend: 文件名` / `frontend: 页面名` / `doc: 文档名` / `meta: 收尾项`。
- **不建、也不用 GitHub label**：仓库里没有 `refactor` / `status:*` 这类标签，进度只写在表里。
- 找卡：Issues 里按标题前缀认，不加任何 label 过滤 —— `https://github.com/jing-hy/EndfieldModController/issues?q=is%3Aissue`
- **全局只允许一个 `doing`**；状态只写在表里，卡上只留证据。

## 开工

1. 读表确认目标是 `todo`，再在卡上确认同一对象；**同一时间只允许一个 `doing`**。
2. 表里该行改 `doing`。
3. 先统计引用面（`grep` 调用方）、结构树缺口、成环点，再动手。

## 收工（按「重构完成判据」判，缺一不可）

1. **分层单向**：编排只调领域，领域只调端口，接口不反向调领域；
2. **编排唯一**：这个流程的顺序只写在一处（不再有第二份编排）；
3. **领域不摸 OS**：领域模块里没有 `open / subprocess / winreg`；
4. **端口由领域定**：接口层实现领域声明的 `Protocol`，组合根注入；
5. **边界有测试**：AST 测试钉住三条红线（见 `emc-feature-dev` §1）。

- 五条全过 ⇒ 表里填 `done` + 证据；卡上留言同一份证据并关掉卡。
- 只过一部分 ⇒ 保持 `doing`（**不许虚报 done**）；把差哪条写进卡。
- **拆包完成不算完成**：结构搬迁 + 守护测试只说明骨架搬出去了。
- 表是唯一状态源：卡上的标题/留言都不算数，别按它判断进度（也别假设有 label 可看）。

## 构建（≠ 发版）

- **一个对象做完就构建一次**（用户 2026-12-06：「搞完一个模块就构建一个」），别攒到最后再打。
- 命令：`python scripts\build_release.py --no-push`
  - 不带 `--release` ⇒ **不受 `RELEASE_DISABLED` 拦**，也不推远端；
  - 自动把版本推进成 `<最新 Release + 1>-beta.<N>`（本地 base 已领先时保留它，不会被拉回）、
    两版（full + lite）都打、写 `dist\build-info*.json`、同步 `modtest`；
  - 产物 `dist\EndfieldModController.exe` / `-Lite.exe` 与带版本号副本；
  - **版本以窗口标题**（`EndfieldModController v…`）核对，exe 属性里没有版本资源。
- 离线 / 上游校验不通：加 `--skip-version-table-check --skip-official-candidates-check`；
  只想跳静态检查：`--skip-checks`。**发版构建不要加这些。**

## 边界

- 纯移动与行为改动分开提交；每个 commit 中间态要能独立跑绿。
- **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
- 只做这张卡的范围，不顺手扩到别的卡（要扩大先问）。
- 启动链里「必须排在 X 之后」的顺序注释**原样搬走**，不重排（排错会复现「面板能开、按键全不生效」）。
- 用延迟 import / 反射绕环 = 没分层；正确做法是调归属或合模块。

## 结束时（v2 合回 main 后）

删本技能、从 `AGENTS.md` 路由表与 `CLAUDE.md` 表里移除，`refactor-v2.md` 归档保留。
