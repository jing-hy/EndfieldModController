---
name: emc-feature-dev
description: 给 EndfieldModController 写/改功能时用：分层规则（编排 → 领域子模块 → 接口层）、模块边界与门面约定、拆包重构顺序、测试与收尾、新增受管组件的落点。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 功能编写

## 1. 分层（新代码按这个写）

```
编排层   少量入口，只负责"按顺序调谁"，不直接碰文件 / 进程
   ↓
领域层   一个领域一个模块（reshade / xxmi / sbm / dlss5 / poser / game-clean）
   ↓
接口层   真正与外部交互（文件、进程、注册表、subprocess），领域模块只调它
```

- 一个模块只做一件事；**上层调下层，下层不 import 上层**，依赖图无环是底线。
- 跨模块用**模块属性调用**（`_state._append_log(...)`），不要 `from .state import _append_log`——后者会让单测 patch 失效。
- 改公开接口必须留门面 re-export，并钉一条导出快照测试。
- 用延迟 import / 反射"绕开"环 = 没分层；正确做法是调整归属或合模块。

## 2. 动手之前

`git branch --show-current`（重构期只在 `v2` 动手）；先定位再改，先声明影响面（前端 / 后端 / 配置 / 测试 / 无）。

## 3. 拆包 / 重构

1. 先统计引用面（`launcher.X` 被多少文件用）、结构树缺口、成环点。
2. **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
3. 纯移动与行为改动分开提交；**每个 commit 中间态要能独立跑绿**。
4. 门面用符号快照钉住；补结构守护测试（行数上限 / 无环 / 分层方向 / 导出完整）。

## 4. 新增受管组件

落点：`<name>.py` 实现 → `config.py` 字段与 `_DATA_ROOT_RELATIVE_FIELDS` → staging 三份平行白名单（`activation.CONTROLLER_OWNED_NAMES` / `initialize.MOD_CONFLICT_IGNORE_NAMES` / `crashwatch._CONTROLLER_DIRS`）→ `initialize` 自检（铺目录类排在 staging / controller 之后）→ `api` 的 status / install / uninstall 与 `_dependency_report` → `updates` 与 `component_versions.json` → 前端 `SWITCHES` / `PROBES`。

三条硬边界：`library/` 只读；不动第三方本体；启动流程不偷偷下载。

## 5. 收尾

```bash
python scripts/run_tests.py --changed        # 日常
python scripts/run_tests.py tests --serial   # 交付前
```

- 改过 `frontend/` ⇒ `python scripts/build_frontend.py`（程序加载的是产物）。
- 改过后端 ⇒ 结构树：refresh → validate(0 error) → build → render → `python scripts/sync_structure.py`。
- 开关类改动：开 / 关 / 启动时重放三条路径都实测，读回真实状态。
- 修过的 bug 补测试并做反向验证（退回修复 ⇒ 测试变红）。

## 验收

贴命令与输出：测试条数、结构树 validate 结果、产物新旧对比、每条自检项；不写"已完成"。
