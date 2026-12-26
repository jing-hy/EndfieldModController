---
name: emc-feature-dev
description: 给 EndfieldModController 写/改功能时用：整洁架构分层（编排 → 领域 → 接口；领域声明端口、接口实现、组合根注入）与模块单一职责、门面约定、拆包重构顺序、测试与收尾、新增受管组件的落点。仅在处理 D:\zmdmod\modecontroller 时使用。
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

- **任何增 / 改 / 删先过分层**：新代码放对层、改动不产出第二份编排、删除不留反向依赖；破坏分层就改归属，不用延迟 import 绕过。
- 一个模块只做一件事；依赖图无环是底线。
- 跨模块用**模块属性调用**（`_state._append_log(...)`），不要 `from .state import _append_log`——后者会让单测 patch 失效。
- 改公开接口必须留门面 re-export，并钉一条导出快照测试。
- 用延迟 import / 反射"绕开"环 = 没分层；正确做法是调整归属或合模块。

**判断该放哪层**（一句话）：是"顺序"→编排；是"决定做什么"→领域；是"怎么动手"→接口。

## 2. 通用纪律（不限于本场景）

- **先修根因**：能修根因就别加重试 / 延迟，技术路线选更能根除问题的方案；用户要重试时先给根因分析再执行。
- **顺手修计划外问题**：遇到报错或计划外 bug，影响面小且副作用可控就当场修掉，不跳过留债。
- **修 bug 先 `grep` 全部调用方**，在共享代码里修一次——只修一个调用点＝换个入口复现。
- **改签名 / 返回值 / 导出名**：先列出**必须到达的每个位置**（调用方 / 测试 / fixture / 配置 / 导出），再谈最小做法。
- **最小实现阶梯**：需要存在吗 → 本仓库已有吗 → 标准库 / 平台自带吗 → 已装依赖够用吗 → 能一行写完吗 → 否则最小实现。
  不为了变短而砍校验；已知上限写成 `shortcut: <上限>, <何时升级>`。
- **缺信息就标 `【待补：…】`** 并列清还缺什么，**不编造**日志 / 路径 / 行号 / 数值。
- 改 `MC_Panel<n>` 遥控指令：`core.inject_panel_lists` ↔ `reshade_addon/src/*.cpp` 是双端契约，**两边一起改**并跑 `panel:hotkey_conflicts`。
- **给用户看的字不写实现**：界面、提示、错误、说明、发布说明里不出现 `dll` / `ini` / `sha256` / 注入库 / staging / 内部函数名；一句话说清"现在怎么了、你该点什么"，技术细节只进日志。解释不了"用户要不要因此做点什么"的字删掉。

## 3. 动手之前

`git branch --show-current`（当前基线为 `main`）；先定位再改，先声明影响面（前端 / 后端 / 配置 / 测试 / 无）。

## 4. 拆包 / 重构

1. 先统计引用面（`launcher.X` 被多少文件用）、结构树缺口、成环点。
2. **先建新模块 → 改引用方 → 再删旧模块**（反过来会撞结构树悬空边死锁）。
3. 纯移动与行为改动分开提交；**每个 commit 中间态要能独立跑绿**。
4. 门面用符号快照钉住；补结构守护测试（行数上限 / 无环 / 分层方向 / 导出完整）。

## 5. 新增受管组件

落点：`<name>.py` 实现 → `config.py` 字段与 `_DATA_ROOT_RELATIVE_FIELDS` → staging 三份平行白名单（`activation.CONTROLLER_OWNED_NAMES` / `initialize.MOD_CONFLICT_IGNORE_NAMES` / `crashwatch._CONTROLLER_DIRS`）→ `initialize` 自检（铺目录类排在 staging / controller 之后）→ `api` 的 status / install / uninstall 与 `_dependency_report` → `updates` 与 `component_versions.json` → 前端 `SWITCHES` / `PROBES`。

三条硬边界：`library/` 只读；不动第三方本体；启动流程不偷偷下载。

## 6. 加测试（先判断值不值得测）

原则见 `CONTRIBUTING.md` §二。一句话：**只测稳定的契约，不测"字面"** —— 用例红了要能指向一处代码，不能只指向一句文案。

**值得测（失败 = 产品坏了）**

1. **后端调用**：点一个动作 ⇒ `bridge.call` 收到的方法与参数（"点了没反应"就是这条）。
2. **状态迁移**：打开/关闭、切分组、切走再回来状态还在。
3. **纯函数**：格式化、解析、判定、边界（0 / 空 / 超长 / 异常）。
4. **落盘与回读**：配置往返、生成的文件内容。
5. **结构契约**：只能用源码形态确认的（层级、导出、调用点必须存在）→ 放 `tests/architecture/`，一条一句话。

**不写（红了也不说明产品坏了）**

- 读 `.py` / `.vue` / `.js` 源码断言"里面有这行字"。
- mount 组件后**逐字断言界面文案**（`正在读取 Mod 库…`）：改个措辞就红。要测加载态就断言**状态**（加载层在、空态不在），别断言那句具体的话。
- 只 `assert x is not None`、拿 mock 调用次数当结论、测试里复算实现。
- 为覆盖率凑数量：一个对象 **3~8 条**，先问"它失败能说明什么"，答不出就不写。

**放哪**：`tests/<组>/test_*.py`（组见 `docs/dev/测试分组.md`）或 `frontend/tests/*.test.js`；辅助代码 `tests/support/`。文件名全局唯一（重名会被 pytest 静默覆盖）。
**隔离**：`tmp_path`、不联网、不碰真实游戏目录与 `runtime`；本机现场（Player.log / WER / 注册表 / 已装驱动）必须打桩。
**领域层**：注入假端口 `tests/support/fakes.py`，只有接口层薄转发才 monkeypatch。
**反向验证**：守护与新修 bug 的回归，退回修复要变红 —— 贴两次输出。

跑法：`python scripts/run_tests.py --changed`（日常）/ `--group <组>` / `tests --serial`（交付前，自动带前端）。

## 7. 收尾

- 改过 `frontend/` ⇒ `python scripts/build_frontend.py`（程序加载的是产物）。
- 改过后端 ⇒ 结构树：refresh → validate(0 error) → build → render → `python scripts/sync_structure.py`；一文件一节点、容器只装同一模块的子模块、不留悬空边与旧 id（判据见 `emc-refactor` 的「结构树验收」）。
- 开关类改动：开 / 关 / 启动时重放三条路径都实测，读回真实状态。
- 每次改完给用户核验前必须构建（构建 ≠ 发版）：`python scripts\build_release.py --no-push`；等待构建时可并行同步结构树（有结构变更先四步刷新再 sync）。

## 验收

贴命令与输出：测试条数、结构树 validate 结果、产物新旧对比、每条自检项；不写"已完成"。
