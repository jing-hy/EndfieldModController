---
name: emc-new-managed-component
description: 把第三方组件（Mod / 插件 / 工具）接成 EndfieldModController 的受管组件（依赖页条目 + 启动页开关 + 启动自检 + 版本检查与更新）时使用。仅在处理 D:\zmdmod\modecontroller 时使用；规定必须同步的落点、三条硬约束与 staging 三份平行白名单。
---

# 给 EMC 新增一个受管组件

对象：`D:\zmdmod\modecontroller`（Python + pywebview，包目录 `endfieldmodcontroller\`，扁平结构）。细则见项目 `AGENTS.md` / `CONTRIBUTING.md`，本 skill 只补"新增组件"这条线。

## 1. 先定形态

| 形态 | 参照 | 装载 = | 开关 = |
| --- | --- | --- | --- |
| 游戏目录 proxy 注入 | `secondary_motion.py` | 替换 `d3dcompiler_47.dll` / `vulkan-1.dll` + `plugin\*.dll` | 真装卸（还原 `.bak`），并认"别人还在用" |
| 包装上游向导 | `poser.py` | 下安装包 → 调上游 `deploy.ps1` | 重命名 `plugin\poser.dll` |
| EFMI Mod 包 | `efmi_jiggle.py` | 往 `EFMI\Mods` 铺目录 | **把目录移出 Mods** |

## 2. 必须同步的落点（漏一处即半成品）

**组件实现**：新建 `endfieldmodcontroller/<name>.py`，仿 `poser.py`：`status()` / `install()`（本地就位零网络）/ `set_enabled()` / `import_pack()` / `verify()` / `repack_from_local()`。

**配置**：`config.py` 字段（`xxx_dir`、`xxx_injection`）+ 属性 `xxx_path` + `_DATA_ROOT_RELATIVE_FIELDS`；默认值按产品语义定，别抄参照物。

**staging 三份平行白名单**（仅"往 `EFMI\Mods` 铺目录"的组件需要，必须三处同步）：
`activation.CONTROLLER_OWNED_NAMES`、`initialize.MOD_CONFLICT_IGNORE_NAMES`、`crashwatch._CONTROLLER_DIRS`。
少任何一处：`find_manual_mods` 会把它当用户手工 Mod → `import_manual_mods` 拷进库、勾选、再从 staging 移走（触发点是 `prepare_launch`，不受 `auto_adopt_manual_mods` 保护）。

**自检 / 接口 / 更新链**：
- `initialize.py`：`_check_<name>()` + `ensure_all()` 调用（铺目录类必须排在 `_check_staging` / `_check_controller` 之后）。
- `api.py`：`xxx_status` / `xxx_install` / `xxx_uninstall`（后两个走 `_persist_injection_switch`，否则界面被旧值弹回）；`_dependency_report()` 加 `report["manifest"]["xxx"]`（依赖页泛型渲染，前端零改动）；`start_full_update()` 一段 + 同步 `_estimate_update_total()` 分母；`pending_component_updates()` 外部键；`update_component()` 分支。
- `updates.py`：`component_versions()` 条目 + `check_updates()` 一节 + `update_<name>()`（**文件名保留资产原名**，版本号从文件名解析）。
- `component_versions.json` 的 `external` 段（发版闸 `check_component_versions.py --strict` 读它）；`alerts.py` 的 `INJECTION_FIELDS`。

**前端**：`LaunchPage.vue` 的 `SWITCHES` 加一条（有真实动作的走 `apply`；受总闸管的加 `locked` / `lockReason` 并进 `RESHADE_DEPENDENT`）；`SettingsPage.vue` 状态查询进 `PROBES`（启动页只放开关，入口放设置页）。

**收尾**：测试（新增 + 受影响的旧断言）→ 结构树（`emc-structure-closeout`）→ `TESTING.md` 追加编号条目。

## 3. 三条硬边界

1. `library/` 只读；组件自己的东西放 `<数据根>\runtime\<组件>`。
2. 不动第三方本体（XXMI / EFMI / ReShade / 乳摇 / Poser）——改了会被上游覆盖、静默失效。
3. 启动流程不偷偷下载：本地就位即零网络；显式入口（依赖页）才 `force=True`。

## 4. "关"要真的关掉

- EFMI 的 `d3dx.ini` 是 `include_recursive = Mods`：改名/挪子目录都挡不住，**必须移出** Mods。
- 共享 loader（乳摇 / Poser）卸载前先问"还有别人在用吗"，"被停用"也算在用。

## 5. 验收

- 开关**开 / 关 / 启动时重放**三条路径都实测，读回真实状态（写了配置 ≠ 生效）。
- 关键文件按 sha256 / 清单 / 大小校验，不只判存在。
- 组件能不能生效若取决于外部条件，文案里说清，不承诺"装了就有效"。
