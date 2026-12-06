---
name: emc-feature-dev
description: 给 EndfieldModController 写/改功能时用：整洁架构分层（编排 → 领域 → 接口；领域声明端口、接口实现、组合根注入）、模块边界与门面约定、拆包重构顺序、测试与收尾、新增受管组件的落点。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 功能编写

## 1. 分层（整洁架构，新代码按这个写）

```
编排层   只负责"按顺序调谁"：不 open、不 subprocess、不读注册表
   ↓
领域层   一个领域一个模块，只负责"这次要不要做、做什么" → 产出清单（纯判断，可单测）
   ↓
接口层   只负责"怎么动手"：文件 / 进程 / 注册表 / 子进程 / 第三方布局
```

**依赖倒置**（这条才算整洁架构）：领域层**自己声明端口**（`Protocol`：Files / Processes / Registry /
Network / Packages / ThirdParty / Observe），接口层去**实现**它，编排层在组合根注入 —— 领域不认识具体实现。

三条红线（写成一条 AST 测试，红着不许合）：

1. `core/` 与 `usecases/` 里不出现 `import os / subprocess / winreg / urllib`；
2. `usecases/` 里不出现 `from ..adapters`；
3. `adapters/` 里不出现 `from ..usecases`（不许反向驱动用例）。

- 一个模块只做一件事；依赖图无环是底线。
- 跨模块用**模块属性调用**（`_state._append_log(...)`），不要 `from .state import _append_log`——后者会让单测 patch 失效。
- 改公开接口必须留门面 re-export，并钉一条导出快照测试。
- 用延迟 import / 反射"绕开"环 = 没分层；正确做法是调整归属或合模块。

**判断该放哪层**（一句话）：是"顺序"→编排；是"决定做什么"→领域；是"怎么动手"→接口。

## 2. 通用纪律（不限于本场景）

- **先修根因**：能修根因就别加重试 / 延迟；用户要重试时先给根因分析再执行。
- **修 bug 先 `grep` 全部调用方**，在共享代码里修一次——只修一个调用点＝换个入口复现。
- **改签名 / 返回值 / 导出名**：先列出**必须到达的每个位置**（调用方 / 测试 / fixture / 配置 / 导出），再谈最小做法。
- **最小实现阶梯**：需要存在吗 → 本仓库已有吗 → 标准库 / 平台自带吗 → 已装依赖够用吗 → 能一行写完吗 → 否则最小实现。
  不为了变短而砍校验；已知上限写成 `shortcut: <上限>, <何时升级>`。
- **缺信息就标 `【待补：…】`** 并列清还缺什么，**不编造**日志 / 路径 / 行号 / 数值。
- 改 `MC_Panel<n>` 遥控指令：`core.inject_panel_lists` ↔ `reshade_addon/src/*.cpp` 是双端契约，**两边一起改**并跑 `panel:hotkey_conflicts`。

## 3. 动手之前

`git branch --show-current`（重构期只在 `v2` 动手）；先定位再改，先声明影响面（前端 / 后端 / 配置 / 测试 / 无）。

## 4. 拆包 / 重构

1. 先统计引用面（`launcher.X` 被多少文件用）、结构树缺口、成环点。
2. **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
3. 纯移动与行为改动分开提交；**每个 commit 中间态要能独立跑绿**。
4. 门面用符号快照钉住；补结构守护测试（行数上限 / 无环 / 分层方向 / 导出完整）。

## 5. 新增受管组件

落点：`<name>.py` 实现 → `config.py` 字段与 `_DATA_ROOT_RELATIVE_FIELDS` → staging 三份平行白名单（`activation.CONTROLLER_OWNED_NAMES` / `initialize.MOD_CONFLICT_IGNORE_NAMES` / `crashwatch._CONTROLLER_DIRS`）→ `initialize` 自检（铺目录类排在 staging / controller 之后）→ `api` 的 status / install / uninstall 与 `_dependency_report` → `updates` 与 `component_versions.json` → 前端 `SWITCHES` / `PROBES`。

三条硬边界：`library/` 只读；不动第三方本体；启动流程不偷偷下载。

## 6. 收尾

```bash
python scripts/run_tests.py --changed          # 日常
python scripts/run_tests.py --group architecture  # 只跑守护（几秒）
python scripts/run_tests.py tests --serial     # 交付前
```

- 测试按被测对象分在 `tests/<组>/`，规范见 `CONTRIBUTING.md` §二「测试规范」；新用例放进对应组，别加回顶层。

- 改过 `frontend/` ⇒ `python scripts/build_frontend.py`（程序加载的是产物）。
- 改过后端 ⇒ 结构树：refresh → validate(0 error) → build → render → `python scripts/sync_structure.py`。
- 开关类改动：开 / 关 / 启动时重放三条路径都实测，读回真实状态。
- 改完一个模块就构建一次（构建 ≠ 发版）：`python scripts\build_release.py --no-push`，见 `emc-refactor`。
- 修过的 bug 补测试并做反向验证（退回修复 ⇒ 测试变红）。

## 验收

贴命令与输出：测试条数、结构树 validate 结果、产物新旧对比、每条自检项；不写"已完成"。
