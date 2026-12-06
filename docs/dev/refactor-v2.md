<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# v2 重构进度

> 真源：**本文件** + GitHub issues（label `refactor`）。开工前读一次，收工更新一次。
> 基线：改动只进 `v2`；`main` 冻结在 `6877f37`。判据与流程见 skill `emc-refactor`。

## 怎样算「一个模块重构完成」（四条同时成立）

1. 结构树里它的 `source` 指向**独立文件**（不再是某个大文件里的行号区间）；
2. 有**守护测试**（行数上限 / 无环 / 分层方向 / 门面导出完整性）；
3. **门面导出快照测试绿**（外部调用方零改动）；
4. `git log -- <新路径>` 里有对应的 `refactor:` 提交。

## 状态枚举

| 状态 | 含义 |
| --- | --- |
| `todo` | 没动 |
| `doing` | 在改（**同一时间只允许一个**） |
| `done` | 四条判据全过 |
| `dropped` | 决定不做（必须写原因） |

## 任务表

| # | 主题 | 范围 | 状态 | 证据 |
| --- | --- | --- | --- | --- |
| 1 | launch 拆包 | `launcher.py` 4553 行 → `launch/` 15 模块 + 267 行门面 | `done` | 结构树 18 子模块 / 49 边无环 / `test_launch_module_layout` |
| 2 | api 拆包 | `api.py` 7861 行 → `api/` 包 + 16 mixin | `done` | 公开方法 246 个一致 / 结构树 16 子模块 |
| 3 | 环境解耦 | 6 个纯函数 + 薄壳（ini 文本、环境、判定） | `done` | `test_launch_pure_helpers` 11 条 |
| 4 | 死代码清理 | 445 行无调用方（migoto loader 等） | `done` | 全库 grep 无引用 |
| 5 | 发布链路封停 | `RELEASE_DISABLED` 闸；`push.py` 默认推当前基线 | `done` | 三入口退出码 1；`--dry-run` 显示 v2 |
| 6 | 文档体系 | AGENTS 72 行 / CONTRIBUTING 107 行 / skills 三个 | `done` | 行数 + 路由表 |
| 7 | **B 档：编排唯一化** | 一个 `orchestrator` 按顺序调 reshade / xxmi / sbm / dlss5 / poser / game-clean 领域步骤，收掉 `launch()` / `initialize.ensure_all()` / `integrity` 三份编排 | `todo` | issue #18 |
| 8 | **C 档：接口层** | `adapters/`（文件 / 进程 / 注册表 / 子进程），领域模块只调接口 | `todo` | issue #19 |
| 9 | 其余巨型文件 | `initialize.py` 3270 / `diagnostics.py` 3690 / `crashwatch.py` 3461 / `core.py` 2860 | `todo` | issue #20 |
| 10 | 合回 main | `ff-only` 合并 → 删 v2 → 恢复 `push.py` 默认 → 删闸 | `todo` | issue #21 |

## 看板（GitHub Issues）

- 全部重构项：`label:refactor`；三列用 label 表示：`status:todo` / `status:doing` / `status:done`。
- 过滤地址：`https://github.com/jing-hy/EndfieldModController/issues?q=label%3Arefactor`
- 起步 #18 B 档编排唯一化 · #19 C 档接口层 · #20 其余巨型文件 · #21 合回 main。
- 本机 token 只有 `repo` scope，建不了 Projects v2 板；要真正的拖拽看板，在网页 Projects 里建一个
  （New project → Board），把这 4 个 issue 拖进去即可 —— 状态仍以 label 为准，两边保持一致。

## 维护规则

- 只改**状态**与**证据**两列；证据必须能复现（测试名 / 行数 / commit）。
- 开工把一行从 `todo` 改 `doing`，同时把对应 issue 的 label 换成 `status/doing`；收工再反过来。
- 填不出证据就不许写 `done`（宁可留 `doing`）。
- v2 合回 main 后，本文件归档为「做了什么」，不要删。
