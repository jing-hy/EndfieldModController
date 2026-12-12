<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# v2 重构清单（按对象排）

> 一行 = **一个要重构的对象**（模块 / 文档 / 页面），不是任务。**状态只认本文件的「状态」列**：仓库没有建 GitHub label；Issues 里的卡只承载讨论与证据。
> **已归档（2026-12-12）：v2 已 ff 合回 main，本文只作复盘留档，不再是状态源。**

## 状态与判据

| 状态 | 含义 |
| --- | --- |
| `done` | 四条判据全过（见下），且填了证据 |
| `doing` | 在改（同一时间只允许一个） |
| `todo` | 没动 |
| `不拆` | 决定不动，写了原因 |

**判据分两档，`done` 只按第二档算**：

- **拆包判据**（只说明骨架搬到了独立文件）：① 结构树 `source` 指向独立文件；② 有守护测试；③ 门面导出快照绿；④ 有 `refactor:` 提交。
- **重构完成判据**（该对象要变成什么，达成了才算 `done`）：
  ① 分层单向（编排→领域→接口，接口不反向）；② 编排唯一（顺序只写一处）；
  ③ 领域不摸 OS（无 `open / subprocess / winreg`）；④ 端口由领域声明、接口实现、组合根注入；
  ⑤ AST 测试钉住三条红线。
  拆包只是前置条件 —— **拆完了但没按目标形态改，仍然算 `todo`**。

## 一、后端模块（阈值：单文件 > 700 行才拆）

> 2026-12-09：四行同时 `doing` —— 用户要求「23–27 未完成的四个模块分别交由子 Agent 并行重构」，
> 这是「同一时间只允许一个 doing」的**经许可例外**（#23 前端接口层 / #24 崩溃监控与诊断 /
> #26 自检与完整性 / #27 Mod 库与控制器生成；#25 已完成不动）。
> 四路各在独立 worktree 分支（`refactor/mods` `refactor/selfcheck` `refactor/diag` `refactor/api`），
> 结构树与构建由主控在整合阶段统一做。

> 2026-12-12：五行同时 `doing` —— 用户要求「34–36、38–39 分别交由子 Agent 并行重构（ds 低档位），
> 主控负责最终处理与合并」，同为**经许可例外**（内置组件 / 游戏原版基线 / 激活与中转 /
> 外壳与入口 / 游戏内覆盖层面板）。五路各在独立 worktree 分支
> （`refactor/builtin` `refactor/baseline` `refactor/activation` `refactor/overlay` `refactor/shell`）；
> 入口文件 `app.py` 的覆盖层段这轮只做原样搬家，覆盖层域改调新服务对象由主控在合并后统一接线。
> 结构树、组映射复核、构建与表/卡收尾由主控统一做。

> 2026-12-12（第二轮）：五行同时 `doing` —— 用户要求「37–43 一并推进，各模块交子 Agent（ds 低档位）开发，
> 主控负责最终处理与合并」，同为**经许可例外**（乳摇 / 触摸形变 / 程序自更新 / 组件更新 / 依赖清单与下载）。
> 第一波四路并行（`refactor/sbm` `refactor/appupdate` `refactor/componentupdate` `refactor/deps`）；
> **触摸形变（#40）排在第二波** —— 它要删的正是组件更新里那几段，必须等 `updates` 结构稳定再删。
> 本轮同时落地两条需求变更：**乳摇改为控制器直接注入（不经 XXMI）**、**触摸形变不再由本程序下载（识别与注入并入通用 Mod 管线）**。
> 结构树、接线、构建与表/卡收尾由主控统一做。
>
> **波次**：第一波四路并行（#37 乳摇 / #41 自更新 / #42 组件更新 / #43 依赖清单与下载）；
> **第二波两路**＝#40 触摸形变（要等 #42 合完才能删那段）+ #45 Mod 下载任务（下游就是 #43 收口的下载原语，等它合并后再动，且与 #42 抢同一个 api 目录）。

| 对象（中文名 / 文件） | 现状 | 目标形态 | 状态 |
| --- | --- | --- | --- |
| 一键启动 / `launch/` | 15 模块 / 3846 行 + 门面 267 | 拆出 `usecases/bootstrap.py`（顺序唯一）+ 端口 + `adapters/` 薄包装；`sequence` 不再直调 procs/spawn/fs | `done` |
| 前端接口层 / `api/` | 8246 → 16 mixin 6948 行 + `usecases/session/` 10 + `adapters/session_ports.py` + 组合根 81 | 只做接口适配：js_api → `usecases`，不承载业务规则 | `done` |
| 崩溃监控与诊断 / `diagnostics.py` | 3697 → `diag/` 9 + `usecases/diag/` 25 + `adapters/diag_ports.py` + 门面 327 | 观测/采集/打包分开，端口由领域声明 | `done` |
| 崩溃判定与证据 / `crashwatch.py` | 3461 → `crash/` 26 模块 + `usecases/crash/` 15 模块 + 门面 313 行 | 监视器 / 证据 / 判定分开，一个模块一件事；端口由领域声明、组合根注入 | `done` |
| 自检与完整性 / `initialize.py` | 3270 → `selfcheck/` 7 + `usecases/selfcheck/` 15 + `adapters/selfcheck_ports.py` + 门面 250 | 自检项按领域拆 + 编排独立 | `done` |
| Mod 库与控制器生成 / `core.py` | 2860 → `mods/` 10 + `usecases/library/` 13 + `adapters/library_ports.py` + 门面 353 | 扫描 / ini 解析 / 产物生成分开 | `done` |
| 多线下载器 / `fastnet.py` | 2256 → `net/` 13 模块 + `usecases/net/` 11 模块 + `adapters/net_ports.py` + 门面 238 行 | 探测 / 调度 / 分片分开：线路选择与门禁进领域、HTTP 与分片原语进接口层，端口由领域声明 | `done` |
| ReShade 部署与探测 / `reshade_integration.py` | 1987 → `reshade/` 4 + `usecases/reshade/` 9 + `adapters/reshade_ports.py` + 门面 373 | 检测 / 部署 / ini 分开：探测、部署、ini 规则各一个用例模块；接口层只做文件与布局原语，端口由用例层声明、组合根注入 | `done` |
| 组件与资产 / `runtime_assets.py` | 1760 → `assets/` 9 + `usecases/assets/` 11 + `adapters/assets_ports.py` + 门面 353 | 清单/载荷/探测分开；来源、选型、基线进领域；展开/导入/修复编排唯一 | `done` |
| 配置与路径 / `config.py` | 1618 → 6 个接口模块 + `usecases/config/` 8 + `adapters/config_ports.py` + 门面 718 | 模型、路径、迁移、读写与发现分开；消除乳摇反向依赖 | `done` |
| Mod 商城与下载队列 / `modstore.py` | 1356 → `store/` 5 + `usecases/store/` 9 + `adapters/store_ports.py` + 门面 191 | 目录/分类/详情/索引/图片各自单一职责；复用既有下载队列 | `done` |
| 游戏目录审计与还原 / `game_clean.py` | 1297 → `gameclean/` 3 + `usecases/gameclean/` 10 + `adapters/gameclean_ports.py` + 门面 236 | 审计、净化、备份与还原分开；旧清单与打桩入口兼容 | `done` |
| 内置组件 / `runtime_deps.py` | 1192 → `builtin/` 9 + `usecases/builtin/` 7 + `adapters/builtin_ports.py` + 门面 188 | 清单 / 安装 / 校验分开；`ensure_all` 顺序与组件清单一处，Streamline 只取九个 dll | `done` |
| 游戏原版基线 / `game_original.py` | 1089 → `baseline/` 6 + `usecases/baseline/` 8 + `adapters/baseline_ports.py` + 门面 234 | 基线 / 校验 / 修复分开；采集与刷新、只读核对、修复与落位各一处 | `done` |
| 激活与中转 / `activation.py` | 1052 → `staging/` 3 + `usecases/activation/` 11 + `adapters/activation_ports.py` + 门面 175 | 解析 / 规划 / staging 分开；stage 顺序只在一处，库安全护栏与双指纹各有归属 | `done` |
| 乳摇物理插件 / `secondary_motion.py` | 919 → `sbm/` 9 + `usecases/sbm/` 10 + `adapters/sbm_ports.py` 325 + 门面 185 | 状态 / 部署 / 数据 / 卸载 / 管理器 / 工具包分开；**注入改为控制器直接注入**（不经 XXMI）：部署一处、注入编排一处、进程与注入原语进接口层 | `done` |
| 外壳与入口 / `app.py` | 930 → `shell/` 6 + `usecases/app/` 6 + `adapters/app_ports.py` + 门面 128 | 窗口 / 绑定 / 事件分开；启动与退出顺序各一处，覆盖层只留构造与关窗 | `done` |
| 游戏内覆盖层面板 / `overlay_host.py` | 923+361+335 → `overlay/` 6 + `usecases/overlay/` 7 + `usecases/panel/` 7 + `adapters/overlay_ports.py` + 门面 182/44/77 | 窗口 / 定位 / 输入分开；生命周期编排一处，入口只调服务三个方法 | `done` |
| Jiggle 触摸形变 / `efmi_jiggle.py` | 885 → 整条删除（净 -1686 行）+ `usecases/library/touch_mod.py` 287 | **不再由本程序下载**：删掉上游查询/下载/校验/进库/自愈/更新入口；识别与归一并入库域，本地已有副本无网络收编 | `done` |
| 程序自更新 / `selfupdate.py` | 833 → `appupdate/` 7 + `usecases/appupdate/` 10 + `adapters/appupdate_ports.py` 227 + 门面 175 | 查询 / 缓存 / 下载 / 替换分开：通道与待安装判据进领域，脚本与环境原语进接口层，替换顺序只在一处 | `done` |
| 组件更新与修复备份 / `updates.py` | 771 → `componentupdate/` 6 + `usecases/componentupdate/` 6 + `adapters/componentupdate_ports.py` 186 + 门面 157 | 版本比对 / 组件更新分开：一键更新的四态判据从接口层搬进领域，PE 版本读取与下载各只剩一份 | `done` |
| 依赖清单与下载 / `dependencies.py` | 768 → `deps/` 8 + `usecases/deps/` 8 + `adapters/deps_ports.py` 75 + 门面 144 | 清单 / 下载 / 解压分开：落位安全判据与批量重试进领域，HTTP 与归档原语进接口层，旧公开名全部保名 | `done` |
| DLSS5 组件 / `dlss5_fetcher.py` | 730 → `dlss5/` 6 + `usecases/dlss5/` 7 + `adapters/dlss5_ports.py` + 门面 163 | 资产 / 版本 / 落位分开：清单与判定进领域、HTTP 与磁盘原语进接口层、端口由领域声明 | `done` |
| Mod 下载任务 / `moddl.py` | 710 → `moddownload/` 8 + `usecases/moddl/` 8 + `adapters/moddl_ports.py` 103 + 门面 119 | 任务模型 / 下载分开：URL 清洗与格式判据进领域、落盘与容器嗅探进接口层，下载顺序只在一处 | `done` |
| 摆姿插件 / `poser.py` | 694 | 临界值下，暂不拆 | `不拆` |
| 其余小模块（filewatch / hot_reload / alerts …） | — | 单一职责，暂不拆 | `不拆` |

## 二、前端页面（阈值：单文件 > 800 行才拆）

> 2026-12-10 定稿（用户要求）：前端五张卡**全部采用 TypeScript**，且前提是**不改动大页面布局与信息架构**，
> 只重做视觉、组件拆分与状态表达。流程分三步：
> ① **#58 展示校准**先出基准 —— 本地视觉 agent 跑起来截现有页面写「结构说明书 + 硬约束」，
> Sonnet 出 2–3 套「同一结构、只换视觉语言」的方案，选定后固化为 token + 基础组件库 + 黄金标准页（TS、mock 可跑）+ 视觉规则说明；
> ② **#46** 落地工程化配置（tsconfig / vue-tsc / ESLint / Prettier / `bridge.d.ts` + mock adapter）；
> ③ #46–#50 各页照 #58 基准重写，**每页完成后截图（默认/空/异常/Overlay）交 Sonnet 看图审**，只出问题清单、本地 agent 修，不改布局。
> 类型只从 `src/lib/bridge` 出（开发 mock / 生产 pywebview 两层），页面里禁止裸 `window.pywebview.api`。
>
> 2026-12-11（用户拍板，经许可并行）：本轮以「主界面骨架 + Mod 库页」为**第一基准页**（正式可用，不是样机），
> 深度 L1（信息架构冻结，视觉 / 组件 / 状态表达 / 代码分层重做）。工程基座（TypeScript / 检查链 / 桥接类型与模拟桥 / 前端分层）
> 随本轮落地，落在下方三张卡里；其余页仍 `todo`，照这套基准推进。三个对象同时 `doing` 属经许可例外。
>
> 2026-12-11 第二轮（用户要求「推进其他所有前端」，经许可并行 5 路）：其余页面照第一基准页重做 ——
> 一个页面一个 lane 子代理，lane 内再派 Sonnet 出静态设计稿（只做静态页）、自己接线；主控最后审核冲突并整合。
> 设置页 / 商城页 / 启动页 / 设置浮窗 / 依赖页 / 下载页 / 辅助页同时 `doing`（经许可例外）；
> 覆盖层与调试预览页在批次 1 整合后做。**口径更正**：卡里写的「一律 `<script setup lang="ts">`」按基准页实际形态执行 ——
> 逻辑一律 TS（视图模型 / 领域），模板脚本与基准页一致保持 JS。

| 对象（中文名 / 文件） | 现状 | 目标形态 | 状态 |
| --- | --- | --- | --- |
| 展示校准（设计基准，前置） | — | 本地视觉 agent 出结构说明书 + 硬约束；Sonnet 出 2–3 套同结构不同视觉的方案；固化为 token + 组件库 + 黄金标准页（TS、mock 可跑）+ 视觉规则说明 + 看图审清单；不接真实桥接、不改布局 | `done` |
| 设置页 / `SettingsPage.vue` | 1439 → 144（装配）+ 8 分区 + 4 行组件 + `domain/settings.ts` 595 + `useSettings.ts` 912 | 按分区拆 8 个子组件；判断下沉领域；**保存顺序只在 `useSettings.save()` 一处**（写值 → 单键 save_config → 600ms 合并同步 → 提示）；主题与语言复用 store 的唯一入口 | `done` |
| 商城页 / `StorePage.vue` | 1033 → 275（装配）+ 5 组件 + `domain/store.ts` 474 + `useStore.ts` 868 | 分类栏 / 工具条 / 卡片 / 详情 / 灯箱分开；R18 三档、分页、分类计数进领域；攒批取图、轮询认输、详情请求作废、滚动恢复、搜索防抖进视图模型 | `done` |
| 启动页 / `LaunchPage.vue` | 911 → 51（装配）+ 4 卡片 + `domain/launch.ts` 454 + `useLaunch.ts` 759 | 启动按钮 / 开关区 / 诊断工具 / 日志分开；门禁判定与状态行进领域；**一键启动顺序字面保留**（门禁→组件→版本表→VC++→launch→跟日志→看结果） | `done` |
| 设置浮窗（含关于）/ `SettingsDialog.vue` + `AboutPage.vue` | 333 → 289 + 114 → 208（内容不删） | 左栏分区导航 / 右栏容器 / 关于块分开；导航与滚动联动进 `useSettingsDialog`，分区跳转与返回顺序只在浮窗外壳一处 | `done` |
| 依赖页 / `DepsPage.vue` | 689 → 105（装配）+ 3 组件 + `domain/deps.ts` 217 + `useDeps.ts` 236 | 操作条 / 摘要三格 / 组件状态卡分开；就位与缺失计数、徽章语气、进度口径、dry-run 分流进领域；1200ms 轮询与六入口动作进视图模型 | `done` |
| 下载页 / `DownloadsPage.vue` | 524 → 135（装配）+ 7 组件 + `domain/downloads.ts` 383 + `useDownloads.ts` 505 | 下载卡 / 汇总 / 队列 / 已下载 / 三类任务卡分开；进度与速度口径、停滞判定、官方修复文案进领域；1 秒轮询与控制动作串行进视图模型 | `done` |
| 辅助页 / `AssistPage.vue` | 406 → 156（装配）+ 3 组件 + `domain/assist.ts` 109 + `useAssist.ts` 336 | 分组 / 就地菜单 / 卡片分开；壁纸互斥**复用 `domain/modlib` 的勾选判断**（不复制）；顺手修了「重新扫描后界面不刷新」 | `done` |
| 游戏内覆盖层 / `overlay/OverlayApp.vue` | 356 → 78（装配）+ 10 个面板子组件 + 领域 `domain/overlay.ts` 256 + 视图模型 `viewmodels/useOverlay.ts` 388 | 首次说明 / 标题栏 / 重载提示 / 两级列表 / 状态点分开；档位循环、灰行判定、状态点文案进领域；桥只用覆盖层专用口（失败落面板内，不弹框） | `done` |
| 调试预览页 / `UiPreviewPage.vue` | 130 | 组件陈列，仅开发用；只按新组件层轻刷新，不分层重构 | `不拆` |
| 主界面骨架 / `App.vue` | 882 | 布局 / 页签 / 宿主分开；TS，照 #58 基准；完成后看图审。**（12-11 完成）**：模板按设计稿重排；拆成 SideBar / TopBar / BootOverlay / DropOverlay；公告、下载徽标、崩溃与注入提醒抽成三个视图模型；启动顺序仍只在外壳一处 | `done` |
| Mod 库页 / `ModLibraryPage.vue` | 857 | 分区 / 卡片 / 选择逻辑分开；TS，并作为**复杂页样板**（封面懒加载 / 选择批量 / 弹窗 / 右键菜单），写法回填 #58 的视觉规则说明；完成后看图审。**（12-11 完成）**：模板按设计稿重排；拆出 ModCard / ItemMenu；分组/过滤/互斥/分类标签进领域层；页面逻辑抽成 useModLibrary（封面串行队列 / 角色墙轮询 / 菜单定位与动作）；去掉「生成控制器」与角色视图冗余开关 | `done` |

## 三、文档

| 对象（中文名 / 文件） | 规模 | 目标形态 | 状态 |
| --- | --- | --- | --- |
| 助手说明 / `AGENTS.md` | 73 | 只留原则 + 路由，逗号 | `done` |
| 助手入口 / `CLAUDE.md` | 26 | 入口 + skill 表 | `done` |
| 维护者清单 / `CONTRIBUTING.md` | 106 | 只留要求与判据，无代码块 | `done` |
| 技能包 / `.agents/skills/`（4 个） | 31 / 51 / 57 / 64 | 一个任务一张卡，极短 | `done` |
| 架构文档 / `docs/dev/架构.md` | 61 → 69 | 按现状写成「编排 → 领域 → 接口」与「视图 → 视图模型 → 领域 → 端口」两侧对称；含一次跨端调用路径、六条不变量、游戏目录写入边界 | `done` |
| 手测清单 / `TESTING.md` | 304 → **删除** | 用户拍板（2026-12-12）：**不再维护手测文档** —— 每次改完由 AI 当场给「这次要亲手验证哪几条」（怎么操作 / 看到什么算过 / 几分钟），用户当场测；历史条目留在 `docs/testing-archive-2026-10.md` 只作排查检索 | `done` |
| 详细使用说明 / `docs/README.detailed.md` | 516 → 200（英 161 → 201，逐节同构） | 与 README 去重、对齐现状 | `done` |
| 使用说明 / `README.md` | 94 → 58（英 95 → 58） | 按功能组织（参考 MaaEnd），只答"用它得到什么"；机制与页面细节归详细文档 | `done` |
| 常见问题 / `docs/FAQ.md`（新增，英 `FAQ.en.md`） | 新开各 53 | 从 README 抽出的快问快答；版本差异、DLSS5/ReShade 现状、启动与 Mod、面板、下载 | `done` |

## 四、跨模块改造（不属于单个文件，挂在 issue 上）

| 主题 | 状态 | 看板 |
| --- | --- | --- |
| 编排唯一化（`ensure_all` 顺序只在自检编排一处、`repair_integrity` 只在完整性一处；启动顺序在 `usecases/bootstrap.py`） | `done` | 分散在各域卡 |
| 接口层 adapters（领域声明端口、接口实现、组合根注入）—— 后端 23 份 `*_ports.py` 全部落地，各域守护钉住「协议方法都有实现」 | `done` | 分散在各域卡 |
| 测试套件 / `tests/`（按被测对象分组 + 测试自身分层） | `done` | #55 **已关闭**（2026-12-06：白名单 30→0、前端 vitest 164 例、8 个提交已推） |
| 整体审核（跨模块六条：依赖单向 / 一件事一个入口 / 门面唯一 / 容器单领域 / 叶子归属 / 树干净）—— 全部对象 `done` 后总审一次。**2026-12-12 总审完成**：六条全过；结构树警告 235 → 18（叶子无接口 193→0、容器缺布局 16→0、布局顺序 8→0），`validate` 0 error；另清掉 5 处重复实现与 1 处反向写盘。证据见第五节；剩余已知项（叶子过粗按项目 700 行阈值不算欠账、两个叶子归属待搬家）已写进 #56 | `done` | #56 |
| 文案与按钮审查（全站文案 `t()` 化与双语齐全 / 同义异形收敛 / 按钮主次层级与危险语义 / 禁用态可解释 / 图标按钮可达性）**＋后端提示文案集中到 `messages/`**（2026-12-12 从 #56 移入）；落地要点：开关说明一句话（≤24 字）、删掉重复与一次性按钮、`scripts/check_copy.py` 与 `test_messages_centralized.py` 两道门禁 | `done` | #64 |
| 测试体系补强（把判据从「人脑」变成「命令」） | `done` | #51（2026-12-12：`check_all.py` 一条命令 + pre-push、`--changed` 组映射守护、重试留痕 + 全量预算、构建默认跑改动测试）；**未做**：自动化盲区脚本、增量覆盖（另开卡） |
| 用例层直连文件系统收口（**147 处 / 33 文件 → 0**；13 个域逐个改走端口，共用判据 `_fs_guard`） | `done` | #65（证据见第五节） |
| 合回 main + 清理临时设施（**2026-12-12 已合**：ff 快进、推 main、删 v2 与 21 个重构分支/worktree、删发布闸与重构期技能） | `done` | #54 |



**跨模块待审清单（2026-12-11 前端落地时识别，全部并入 #56 整体审核，不在单卡里消化）**

| # | 事项 | 为什么跨模块 | 审核时的判据 |
| --- | --- | --- | --- |
| 1 | 前端分层契约尚未并入审核六条 | 前端现在是「视图 → 视图模型 → 领域 → 端口」，与后端「接口 → 用例 → 适配器」是对称的两套，但六条判据目前只按后端语境写 | 六条里①②④要补前端对应项，并给出检查命令（ESLint 规则 + 三条架构守护）；不得只按后端过 |
| 2 | 桥接类型只到方法名 | `lib/bridge/types.gen.ts` 由后端接口层生成，但**参数与返回仍是 `unknown`**；页面 100+ 调用点没类型 | 逐方法补签名（或从后端注解生成）；类型化后页面里 `as any` 归零 |
| 3 | 样式合规扫描只覆盖 TS | ESLint 的「不写死颜色」只作用 `src/**/*.ts`；`.vue` 模板与 CSS 未纳入，旧页还有内联 `var(--…)` 与个别 `#hex` | 扫描范围扩到 `.vue`（模板属性）与 `styles/**`；命中清零或写进白名单并说明 |
| 4 | 新旧页面并存 | 商城 / 启动 / 设置 / 下载 / 依赖 / 辅助仍是旧结构 + 内联样式，与新组件层（`styles/components.css`）并存，密度与观感与基准页不一致 | 六条里的「容器只装一个领域」「一件事一个入口」按页复核；每页重写时删「兼容旧页面」段里对应条目 |
| 5 | 文案 i18n 未全量收口 | 新代码强制 `t()`，旧模板仍硬编码中文；没有模板级守护 | 审核时给「裸中文」的判定口径与检查脚本；旧页随重写消除 |
| 6 | 覆盖层未做配色回归 | overlay 与主界面共用令牌，换版后产物 101→120 KB，只验了主界面 10 套配色 | 覆盖层补 10 套配色截图对照（浅色/深色各一套组件形态） |
| 7 | 结构树 8 个 deprecated 节点 | 本轮把 `crash-poll` / `mods-menu` / `mods-render` 等标 deprecated 并指向新节点；是否还有别的过期节点、入边是否都改指新家 | 树干净：`validate` 0 error + 「叶子无接口 / 叶子过粗 / 容器缺布局」警告清零 + deprecated 列表逐条复核 |
| 8 | 测试组映射未复核 | 新增 `tests/architecture/test_bridge_types_sync.py` 等 3 个守护、`frontend/tests/*.ts` 5 个用例，`run_tests.py --changed` 的组映射可能挑不到它们 | `--changed` 改到对应源码时必须挑出这些测试；挑不出即视为假绿 |
| 9 | 出图/类型生成工具链的可移植性 | `ui_demo_build` / `ui_shots` 依赖本机 node + playwright 浏览器；`gen_bridge_types` 依赖后端源码路径 | 换机器（或干净 clone）能否复现；不能就写清前置条件到文档，或降级为可选脚本 |
| 10 | 设计稿的发布边界 | `frontend/design-ref/` 已入库（约 120 KB），是设计参考、不参与构建 | 确认 release 打包范围不含它（或明确保留），并在文档里写清用途，避免以后被当成构建输入 |
| 11 | 设计方交付的 preview.html 可能「看着正常、切不动」 | 设置页那份交付时内联脚本有语法错误（示例数据写成单引号跨真实换行），5 个切换函数全没定义；每轮的 preview 都必须真渲染一遍再验收 | 接手新设计稿时先 `node --check` / 真开一次，把切换按钮点一遍 |
| 12 | 演示夹具与真实页面差距大 | 商城 / 依赖 / 下载三个 lane 都要另写注入假端口的脚本来截「有数据」的图 | **已补（2026-12-12）**：夹具加 `?scenario=rich`（依赖清单 5 条 / 商城 3 条含分类计数 / 下载队列 2 项），`ui_shots --states rich` 可直接截真实行 |
| 13 | 设计稿新增令牌未收编 | 设置 / 下载 / 商城三份设计稿各提了自己的新令牌（进度高、封面宽、停滞底），落地全在页面 scoped 里用既有阶梯凑 | 决定哪些进 `tokens.css`、哪些永久留在页面，别两边各写一份 |

## 五、完成证据（按对象记，`done` 必须能复现）

### 合回 main + 清理临时设施（#54，2026-12-12）

| 判据 | 证据 |
| --- | --- |
| 合并方式 | 先推 `v2`（远端 `a178087f → 50ae625c`，26 个提交）备份；再 `git switch main && git merge --ff-only v2` 快进 267 个提交（`6877f37 → 50ae625c`），无冲突、无 merge 提交 |
| 推送 | `python scripts/push.py`（默认分支已改回 main）→ 远端 `5ab3199b → 398ae97a` **270 个提交**，本地与远端一致 |
| 发布闸 | `RELEASE_DISABLED` 删除，`build_release.py --release` / `prepare_release.py` / `upload_release_assets.py` 恢复可用；**本轮不发 Release**，版本仍是 `2.0.0-beta.38` |
| 临时设施 | `emc-refactor` 技能删除（AGENTS 路由表、CLAUDE 技能表同步移除，check_docs 已过「3 个 skill」）；21 个 `refactor/*` 分支删除；21 个 worktree 目录移除（旧副本内容都已在 main 上，逐个核对过）；`push.py` 默认分支改回 main |
| 文档 | AGENTS 基线节改为「main 即发布基线」；`refactor-v2.md` 标注已归档、不再是状态源 |
| README | 版本行未动（与最新 Release 挂钩，等发版时才改） |

**合并前一刻的读数**：后端 2308 passed、前端 320 passed、结构树 `validate` 0 error、构建 `build_release.py --no-push` 通过（2.0.0-beta.38）。



### 用例层直连文件系统收口（#65，2026-12-12）

| 判据 | 证据 |
| --- | --- |
| ① 清零 | AST 扫描（`write_text/read_text/mkdir/iterdir/glob/unlink/is_file/is_dir/exists/stat/shutil.*`，只认 `ports.*`）：**147 处 / 33 文件 → 0**，13 个域全部清空（自检 73、Mod 库 26、下载器 19、组件更新 15、诊断 7、依赖 3、面板 3，其余各 1） |
| ② 共用判据 | 新增 `tests/architecture/_fs_guard.py`：一条判据给所有域用，各域只在自己的 `test_<域>_module_layout.py` 里加一行 `assert_no_direct_fs_calls`。**口径比原来严**：只读探测（`is_file/is_dir/exists/stat`）也算「动手」—— 只读看似无害，但同样让领域伸到文件系统里，换存储形态就得改领域代码 |
| ③ 端口 | 各域自己声明、接口层实现、适配器一行薄转发：Mod 库 `Files` 补 7 个（`is_dir/is_file/exists/subdirs/children/glob_children/rel_path`）、组件更新补 4 个、诊断补 2 个（`ensure_dir/glob_paths`）、依赖补 2 个；自检 / 下载器 / 面板 / 配置 / 激活 / ReShade / 会话**一个都没补** —— 端口早就有，缺的是用例层没用 |
| ④ 消掉的重复实现 | 下载器「把已存在目标搬成工作文件」用例层与接口层各一份（接口层那份 `adopt_existing` 一直没人调）；Mod 库热键与动作清单各拼一份「相对路径 + 反斜杠转向」；ReShade 面板自己开文件数行数与接口层读文本两份；诊断适配器里自带一份建目录。全部收敛到接口层唯一实现 |
| ⑤ 反向验证 | 13 个域各变红一次（每域抽一处改回直连 → 该域守护红 → 还原绿）。抽样：`scan.py:50 library_root.iterdir()`、`views.py:150 path.read_text()`、`persist.py:35 path.parent.mkdir()`、`versions.py:34 dlss5_dir.glob()`、`transfer.py:94 dest.parent.mkdir()` |
| ⑥ 顺带修的真缺陷 | `archive_check` 读 7z 文件头后没关句柄（每个压缩包漏一个）；`net` 三条下载路径 + `github` + 官方基线 + Poser 探测 + UI 自动化一共 9 处捕获 `HTTPError` 后没关（它带文件体）；4 个下载测试的本地服务只 `shutdown` 没 `server_close`。这些是 `pytest -W default` 里 18 条 `ResourceWarning` 的来源，现已 **0 条** |
| ⑦ 回归 | 后端 **2307 passed**、前端 **320 passed**、`tests/architecture` **409 passed**；`vue-tsc` 0 error、`eslint` **0 warning**（原 6 条 `any` 已去）；`check_copy`/`check_docs` 绿；结构树 `validate` 0 error；`build_release.py --no-push` → **2.0.0-beta.36** |

### 整体审核（#56，2026-12-12 总审）

| 判据 | 证据 |
| --- | --- |
| ① 依赖单向 | AST 全仓扫描：`usecases/` 的 `os/subprocess/winreg/urllib/shutil` 导入 **0 处**（本轮把 `shutil` 也纳入红线，抓到并修掉崩溃取证 1 处）；`usecases → adapters` **0 处**、`adapters → usecases` **0 处**；后端 28 个包之间**包级成环 0**。`launch/sequence.py` 依赖 `usecases.bootstrap` 是**组合根**（组装 `build_ports()` 注入用例），启动顺序仍只在 `usecases/bootstrap.py`。前端：视图 → 视图模型 → 领域 → 端口单向，`eslint` 领域层禁令 0 命中 |
| ② 一件事一个入口 | 消掉 **5 处重复实现**（都在崩溃取证域）：崩溃包的「最近一个包」、崩溃记忆读写、启动失败台账读取、报告落盘、Player.log 尾巴 —— 原先用例层与接口层各一份，统一走端口。剩下的多份都写明理由：原子写主实现在 `fsutil`，另有 6 处语义不同（临时名要带 pid+线程且必须同盘 / 读全文改一行 / 分片改名 / 图片落位 ×2 / 停放与还原）；版本比较唯一 `version.parse_version`，其余是函数内转派；重试 3 份（批量组件 / 激活复制 / 分片）、解压 4 份（依赖 / 运行库 / 诊断包 / 内置组件），各有各的对象 |
| ③ 门面唯一对外面 | 跨顶层包**越级 import（直接 import 别家内部子包）0 处**，调用方一律经顶层门面。本轮给 **187 个叶子补了 587 条接口**（原先「叶子无接口」193 条），下载器 / 净化 / 崩溃取证 / ReShade / 商城 5 个原本 API 为空的门面现在都有对外入口；修掉 8 个重复 API 键。已知口径：Mod 库门面有 164 个兼容名，按「一行一个动作」只登记真实入口，不做逐名登记 |
| ④ 容器只装一个领域 | 拆掉两个混装容器：`backend.components`（资产运行库 + GitHub 访问 + 离线包 + RabbitFX + 版本表）里资产运行库整棵子树晋升为独立 `backend.assets`，剩下的改名 `backend.bundle`（随包组件与上游查询）；`backend.game` 里的「游戏目录审计与还原」晋升为独立 `backend.gameclean`，并删掉它 source 里属于乳摇域的那条旧引用。删掉 5 个 deprecated 节点并把 `changes/` 与布局里的旧 id 一并改掉。现在后端 = 28 个域，一个容器一个领域 |
| ⑤ 归属复核 | 搬了 5 处（资产运行库 / 目录审计还原 / 随包组件上游 / 两棵 deprecated 子树）；逐个反查主要调用方后**留在原处并写明理由** 2 条：`nr-autostart`（主调用方在崩溃取证与自检）与 `hot-reload`（主调用方是接口层 14 个 mixin 与面板）现在挂在「一键启动」下，搬它们要动 9 / 20 个调用点与门面导出，属独立一张卡的范围 |
| ⑥ 树干净 | `validate` **0 error**；警告 **235 → 18**：叶子无接口 193→**0**、容器缺布局 16→**0**、布局顺序不全 8→**0**，剩「叶子过粗」15+1 与「箭头未锚定」1 条汇总。为写布局补了 **55 层渲染数据**；`build` + `render`（2.4 MB）+ `sync_structure`（868 文件）通过。**「叶子过粗」为什么不清**：该警告阈值是 280 行，本项目拆包阈值是 **700 行**；664 个叶子里只有 3 个真超 700（覆盖层 C++ 单体 1200 / 构建脚本 891 / 配置模型 718），其余 67 个落在 280–700，按本项目判据不算欠账 —— 为消警告去拆正常大小的模块，等于把判据反过来绑住架构 |
| 技术债（顺带清） | 崩溃取证域 5 个用例文件不再直连文件系统（`write_text`/`mkdir`/`shutil.copy2`/`make_archive`/`iterdir` 全经端口）；新增端口方法 `ensure_dir` / `size_of` / `recent_crash_dirs` 与两条守护：`shutil` 进 OS 红线、用例层**不许直接调用** `write_text/read_text/mkdir/iterdir/shutil.*`（只认 `ports.*`）。反向验证：塞回一处 `path.write_text` → 1 条红；还原 → 11 条全绿。另清掉 `bundle.py`/`memory.py` 里重复的 `import`（`memory` ×4、`verdict` ×2、`advice` ×2、函数内 `import json` ×4） |
| 回归 | `python scripts\run_tests.py tests --serial --attempts 1` → **2296 passed** + 前端 **320 passed**；`vue-tsc` 0 error、`eslint` 0 error；`check_copy`（裸中文 0 / 缺英文 0 / 拼装片段 0）、`check_docs` 绿；`build_frontend` → `index.html` 499 KB / `overlay.html` 126 KB；`build_release.py --no-push` 通过 → **2.0.0-beta.35**（完整版 25,376,169 B / Lite 25,188,057 B） |
| 结构树现状 | 763 模块 / 664 叶子 / **1557 API**（972 → 1557）/ 1138 依赖 / 99 层布局 / 深度 5 / planned **0** / deprecated **0** |

**跨模块待审清单（13 条）去处**

| # | 结论 |
| --- | --- |
| 1 前端分层契约 | 已并入：`eslint`（视图/视图模型只经组合根、领域层禁框架与端口、颜色只来自令牌；`.vue` 已纳入）+ 三条架构守护（桥接边界 / 桥接类型漂移 / 主题白名单）+ 本轮新增的样式越界守护 |
| 2 桥接类型签名 | 生成器除方法名外补抓参数名 / 注解 / 默认值 / 返回注解，产出 **187 条签名**；`call()` 用字面量方法名时实参与返回都有类型，105 处调用点**一处没改**即编译通过；守护 2 → 5 条（签名覆盖全部方法 + 映射口径不回退），反向验证 2 条各变红一次 |
| 3 样式扫描范围 | 新增 `tests/architecture/test_frontend_style_scope.py`：扫 `.vue`（模板 / `<style>` / `<script>` 三段）、`.css`、`.js`、`.ts` 的 `#hex` / `rgb()` / `hsl()`；判据落在「声明属性名是否以 `--` 开头」（令牌定义合法），白名单按**具体字面量值**登记并配「只许缩小」的守护。真越界 2 处（`#80ff00` 防撞色）已建成页面令牌 |
| 4 新旧页面并存 | `styles/components.css` 的「兼容旧页面」段已清空；七页均按设计稿重写并过 `check_design_parity` |
| 5 文案 i18n | 判定口径 = `check_copy.py`：模板裸中文 / 缺英文 / 拼装片段三条硬闸，当前全 0 |
| 6 覆盖层配色回归 | **未做**：需 10 套配色 × 深浅两态的截图对照，属视觉轮 |
| 7 结构树 deprecated | 5 个全部删除（入边本为 0），`changes/` 与布局里的旧 id 一并改掉；planned 17 → 0 |
| 8 测试组映射 | 抓到两处真缺口：`web/` 整条没落组、**`--changed` 从不跑前端用例**。已补（命中前端组即跑 41 个用例文件 / 320 例），守护 +2 条并反向验证 |
| 9 工具链可移植性 | 演示构建 / 批量截图脚本把前置条件写进自身说明，缺截图引擎与缺浏览器分别报中文错误并给命令 |
| 10 设计稿发布边界 | 已确认不进发布包（随包只有界面产物 / 三份随包数据 / 面板），结论与用途写进 `docs/dev/发布包说明.md` |
| 11 preview 可渲染 | 7 份 `preview.html` 内联脚本 `node --check` 全过；历史那份语法错误已不存在 |
| 12 演示夹具 | 已补 `?scenario=rich` |
| 13 设计稿新增令牌 | 落在页面 scoped 并已注明；本轮再多一个页面令牌 `--dep-badge-success-tint` |

**按钮文案 ↔ 行为一致性（维护者 2026-12-12 留言）**：全站可点动作逐个对照后修 11 处 —— 「浏览」→「选择…」（实际弹系统选择框）、两处「打开」→「打开目录」（走资源管理器）、关于页三个目录入口 →「打开日志目录 / 打开数据根 / 打开程序目录」、日志卡「导出日志」→「导出诊断包」（导出的确实是整个包）、「打开插件界面」→「打开乳摇管理器」（开的是插件自己的窗口）、依赖页空态「重新扫描」→「重新读取」（只重读状态不扫库）；**删掉 2 个重复入口**（辅助页空态与工具栏同一件事、商城状态行与工具栏同一件事）；新手引导两步指向已下线按钮 / 与实际按钮不同字，已改。英文词典同步，僵尸条目清 2 条。


### 文案与按钮审查 / 跨模块文案收口（#64，2026-12-12；含原 #56 的「硬编码提示文案集中」）

| 判据 | 证据 |
| --- | --- |
| ① 体量 | `t()` 唯一中文键 **1217 → 1081**、总字数 **19,700 → 10,962（-44%）**；>30 字的长文案 **173 → 51**（剩下最长的两条是演示预览页的假数据与「让 AI 帮你修」的提示词，有意保留）。开关说明统一压到一句话（≤24 字）：设置通用区原来 253 / 198 / 189 / 177 / 160 字的五段说明全部重写 |
| ② 按钮 | 设置浮窗 **45 个按钮 + 6 个探针 → 21 个按钮 + 0 探针**；维护区 25 → 3（还原游戏本体 / 结束残留进程 / 导出诊断包）+ 更新通道；「调试」分区并入「关于」（运行环境与三个目录入口留下），左栏 8 类 → 7 类；依赖页「检查并补齐」下线（= 一键启动自带的自检）。删掉的都是重复入口或一次性历史项，逐条清单留言在卡上 |
| ③ 门禁 | 新增 `scripts/check_copy.py`：模板裸中文 / 缺英文 / 拼装片段（硬闸）+ 僵尸条目 / 超长文案（只报告），接进构建（与 `check_docs` 同级），并有 5 条反向验证（`tests/tools/test_copy_compliance.py`）。当前 **裸中文 0 / 缺英文 0 / 拼装片段 0**，僵尸条目 1（演示夹具专用，按"在用"处理） |
| ④ 英文 | 词典按新键重建（`en/zz-copy.js`），删掉 305 条已无源码引用的旧条目；演示夹具 / 预览页用到的键算「在用」，不会被误删 |
| ⑤ 后端提示文案集中 | 新增纯数据包 `endfieldmodcontroller/messages/`（容器 + 6 个域片段 + `msg(key, **params)`，零 import）；**739 → 75 处**：接口层、界面会话、Mod 库与激活、下载与组件、诊断与崩溃、启动与覆盖层与面板都搬完。判据在 `tests/architecture/test_messages_centralized.py`（扫 raise / 字典提示键 / return 中文串），`MAX_PENDING = 75` 钉住不许回升；剩余 75 处分在 misc 工具模块（GitHub 请求、热重载、Mod 备份、压缩包检查等），下一轮按同一判据收口 |
| ⑥ 产品变更（用户拍板） | 「外部注入」下线（实机跑不通，旧配置一律按经注入库处理）；「调试」分区并入「关于」；维护区只留三个动作 |
| ⑦ 顺带修的既有问题 | 辅助页工具栏与行内菜单撞成两个「打开目录」（改成「打开 Mod 库目录」）；`SettingSwitch` 漏 `import t()`；崩溃修复文案还指向已下线的「撤销清除」；文案门禁原先只认第一处 `@no-render` 声明 |
| ⑧ 回归与构建 | `python -m pytest tests -q` → **2289 passed**（重构前 2274）；前端 vitest **320 passed**、`vue-tsc` 0 error；`check_design_parity` 六页全 OK；结构树 `validate` **0 error**（767 模块 / 668 叶子 / 972 API / 1138 依赖）；`build_release.py --no-push` 通过 → **2.0.0-beta.33** |

### 手测清单下线 + 测试体系补强（#51，2026-12-12）

| 判据 | 证据 |
| --- | --- |
| 删除与引用清理 | `TESTING.md` 删除（304 行）；引用改掉 5 处（`AGENTS.md` 路由表、`CLAUDE.md` 入口、`CONTRIBUTING.md` 抬头与 §二 第 5 条、`docs/README.md` 索引），归档文件说明改成「仅作排查检索」；`grep TESTING.md` 只剩 `RELEASE_NOTES.md` 的历史记录 |
| 新规则 | 改完**直接给用户「这次要亲手验证哪几条」**（怎么操作 / 看到什么算过 / 几分钟），用户当场测；不再往文档里追加条目，编号沿用 |
| 构建默认跑改动测试 | 默认 `--changed`（改了源码却挑不出测试 ⇒ **直接中止**，不许带假绿构建）；`--with-tests` 全量；`--skip-tests` 跳过 |
| 一条命令 | `scripts/check_all.py`：测试（相关/全量）+ 前端 check（`--full` 加 vitest）+ `check_docs` + 全量语法；任一失败退出码 1；`--install-hook` 装 pre-push |
| 组映射守护 | 新增 7 条（`tests/architecture/test_changed_group_mapping.py`）：组↔目录一一对应、前缀路径存在、测试组都登记、**每个已入库源码包至少被一个组覆盖**、源码/文档前缀不重叠、mixin 分派真生效。首跑抓出 3 处真实欠账：`sbm_facade_ports.py` 陈旧前缀 ×2（已删）、`nr_autostart.py` 未覆盖（补进 reshade-dlss）、`api` 走 mixin 特判却没有守护（补测试钉住） |
| 偶发失败留痕 | 重试后才通过 ⇒ 自动追加 `docs/dev/flaky.md`（**不是垃圾桶**：同一处反复出现即真 bug）；全量耗时预算 240s，超了只警告 |
| 现状（边界） | `#64`（文案集中化）正在另一路进行：`messages/` 未提交、6 条守护因「用例层 import `messages` / 一句文案搬了位置」而红 —— 这些**归该卡**，本卡不动。本轮只按用户许可修掉它带进来的 3 处未闭合字符串（`usecases/activation/dependency.py`，否则全仓 compileall 失败、conftest 导入即崩）；全量绿要等 `#64` 收尾 |
| 回归 | `test_changed_group_mapping.py` + `tests/tools`：**39 passed**（5s）；`tests/architecture` 全组 **384 passed / 6 failed**（6 条红全来自另一路文案集中化，非本卡）；`compileall endfieldmodcontroller scripts tests` 通过 |
| 提交 | `b339ba25`（12 文件，+386 / −343） |

### 后端五卡：内置组件 / 游戏原版基线 / 激活与中转 / 外壳与入口 / 覆盖层面板（#34 #35 #36 #38 #39，2026-12-12）

> 五路并行（经许可例外）：内置组件 / 游戏原版基线 / 激活与中转 / 外壳与入口 / 游戏内覆盖层面板，各在独立 worktree 分支；主控负责审 diff、合并、接线、结构树与构建。

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 四域各一套 AST 守护全绿（覆盖层 14 / 外壳 15 / 激活 13 / 基线 21 条）：接口层不 import 用例层与适配器、包内无环、用例层只认识纯数据与同层兄弟；主控另做全量静态扫描 —— `usecases/overlay`、`usecases/panel`、`usecases/app`、`usecases/activation`、`usecases/baseline` 的 `os/subprocess/winreg/urllib/ctypes/webview` 导入 **0 处**，`overlay/`、`staging/`、`shell/`、`baseline/` 的反向 import **0 处** |
| ② 编排唯一 | 覆盖层生命周期只在 `usecases/overlay/service.py`（入口文件只剩构造与关窗，主控收口后守护钉住“旧四段不许长回来”）；启动顺序只在 `usecases/app/startup.py`、退出顺序只在 `shutdown.py`；`stage_and_prepare` 顺序只在 `usecases/activation/stage.py`；基线的采集 / 只读核对 / 修复各一处；内置组件的 `ensure_all` 顺序与组件清单各一处 |
| ③ 领域不摸 OS | 见 ① 的 0 处导入；覆盖层两个用例包连 `ctypes` 都没有（Win32 全在 `overlay/`）；内置组件的网络与进程原语全在 `builtin/` |
| ④ 端口由领域声明 | 覆盖层 6 端口 32 方法（含面板子域 4 端口 6 方法）、外壳 14 端口 56 方法、激活 4 端口、基线 5 端口 27 方法、内置组件 11 端口 43 方法；适配器一律零判断薄转发，组合根由门面 `build_ports()` 注入 |
| ⑤ 边界有测试 | 五域守护 75 条 + 新增行为用例（覆盖层服务、激活用例）；**反向验证 12 条各自变红一次并还原**：覆盖层（塞 `import os` / 反向 import / 删 `Windows.hide`）、外壳（锁塞 `import os`）、激活（`guard` 塞 `import os` → 2 条红、`staging/files` 反塞 usecases → 1 条红）、基线（3 条）、内置组件（`plan` 塞 `import os` / `files` 反塞 usecases / 删 `ArchivesAdapter.merge_tree`） |
| 规模 | 覆盖层 923+361+335 → 182/44/77 门面；外壳 930 → 128；激活 1052 → 175；基线 1089 → 234；内置组件 1192 → 188。产品代码单文件最大 350 行（激活 `stage.py`），无一超过 700 行阈值 |
| 回归 | 后端全量 **2109 passed**（重构前 2030，新增 79 条守护与用例）、前端 vitest **317 passed**；五域专项组（architecture/misc/launch/activation/game/components）逐轮全绿 |
| 结构树 | 新增 5 个域容器 + 97 个节点：覆盖层独立成域（窗口宿主 / 面板动作两块），内置组件与游戏原版基线从叶子晋升独立域，外壳补接口层/用例层/适配器/门面，激活删掉 5 个“同一文件行区间”旧节点后按分层重建；入边全部改指新门面（含 `changes/` 里的旧 id）；`validate` **0 error**（641 → 660 模块 / 561 叶子 / 808 API / 1128 依赖 / 深度 6），警告 **272 条与重构前持平**（都是既有噪音） |
| 提交 | `4272a6d2` 覆盖层 + `224f0cdc` 激活 + `d7a6c53b` 外壳 + `99da23b1` 基线 + `de669246` 内置组件 + `d726179f` 入口接到覆盖层服务（覆盖层编排只剩一处）+ 五个 merge 提交 |
| 顺带修的既有断线 | 入口从未把 `on_shown` 接到 `OverlayApi.note_panel_shown` ⇒ `open_seq` 永不递增、「呼出就重读档位」实际只在首屏生效；新服务把它接上并有测试钉住 |

### 前端第二基准轮（7 个页面，2026-12-12，卡 #46–#48 / #59–#62）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 视图只装配（启动 51 / 商城 275 / 依赖 105 / 辅助 156 / 下载 135 / 设置 144 行）；判断在 `domain/{launch,store,settings,deps,assist,downloads}.ts`（纯函数，eslint 拦 vue 与端口）；编排在 `viewmodels/use*`；桥接只经 `lib/bridge`。跨 lane 扫 95 个文件：0 个裸 `window.pywebview`、0 个领域层 import vue、0 个共享文件越界、0 个测试文件重名 |
| ② 编排唯一 | 一键启动顺序一处（`useLaunch.oneClick`，注释写明重排会复现哪几起事故）；设置保存一处（`useSettings.save`）；下载快照轮询一处（`useDownloads`）；商城搜索防抖一处；辅助页菜单定位复用 `lib/floatingMenu` |
| ③ 领域不摸 OS | 前端对应的判据是「无 vue / 无桥接 / 无 DOM」：6 个领域文件全过 eslint `no-restricted-imports` |
| ④ 端口 | 沿用基准页形态：端口由 `lib/bridge` 组合根选择，页面与视图模型只 import `lib/bridge.js` 的 `call` / `callQuiet` |
| ⑤ 边界有测试 | vitest **188 → 285**（新增 97 条：启动 27 / 商城 23 / 设置 9 / 依赖+辅助 9 / 下载 29）；`architecture` 228 绿；既有契约（商城 7 个用例、设置浮窗 27 条、引导落点、下载页状态）**未改断言**仍全绿 |
| 结构树 | `validate` **0 error**；前端新增 66 个节点（领域 6 / 视图模型 8 / 页面装配 6 / 组件容器 9 / 组件 35），页面与视图模型补了依赖边；旧的「一页一叶子」4 个节点晋升为容器 |
| 视觉 | 6 页 × 深/浅两套底色出图（`_tmp/shots/landed`）；10 套配色由各 lane 自查 + 主控复核。设计稿在 `frontend/design-ref/pages/<页>/`（4 页设计方交、依赖页由落地方代补），不参与构建 |
| 构建 | `web/dist/index.html` 569 KB、`overlay.html` 118 KB 已刷新；`build_release.py --no-push` 通过，版本推进到 **2.0.0-beta.20**，两版离线包已出（组件版本表 XXMI-Libs 表 v1.4.5 / 上游 v1.4.6 过期，本轮按离线构建参数跳过，发版前需更新表 + 重打离线包） |

**照设计稿返工（2026-12-12 第二轮验收）**：维护者判定"落地是自己拼的、不是照 Sonnet 稿"。新增 `scripts/check_design_parity.py` 量化后返工六页（启动 / 商城 / 设置 / 下载 / 依赖+辅助 / 覆盖层）：
- 判据：设计稿 `components.css` 的类，落地覆盖率 ≥95%、自造类 0；设计稿可写 `@no-render` 声明本页不渲染的全局宿主类（对话框 / Toast）；
- 做法：样式整份搬进 `styles/pages/<页>.css`（不碰共享样式）、模板类名与 DOM 照 `preview.html`、数据与事件不动；
- 结果：启动 **100%** / 下载 **100%** / 覆盖层 **100%** / 依赖辅助 **100%** / 商城 **95%** / 设置 **95%**，自造类全部为 0；
- 通用类收口：各页样式里与共享层重复的 `.btn* / .card* / .badge* / .empty-*` 值已对齐；商城两条本地差异（次按钮底色、空态间距）加 `[data-page="store"]` 作用域，不再全局覆盖其它页；
- 依赖 / 辅助的设计稿由 Sonnet 重新交付（927 行 rules / 738 行 preview，真浏览器 0 报错）。

**Mod 库页技术债收口（2026-12-12）**：`styles/components.css` 的「兼容旧页面」段已清空——无消费者的 `.two-col` / `.page-sub` 删除，仍被外壳与启动页日志卡使用的类改归正式段；Mod 库页 7 处内联 `style` 全部改成类（新增 `.char-grid` / `.char-avatar.is-letter` / `.text-muted`）；结构树 3 个 `deprecated` 节点（库渲染 / 单 Mod 操作 / 崩溃轮询）删除并把外壳容器的依赖边改指新节点，渲染布局同步清理。

### 游戏内覆盖层 / `overlay/OverlayApp.vue`（#63，2026-12-12）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 页面 **78 行只装配**（`script setup` 只有一条 import 链 + 一次解构）；10 个子组件各自一件事（首次说明 / 标题栏 / 重载提示 / 提示块 / 两级列表 / 动作行 / Mod 卡 / Mod 详情 / 页脚 / Toast）；判断在 `domain/overlay.ts`（16 个纯函数：阶段判定 / 下一档 / 禁用与原因 / 显示名 / 进度文案 / 状态点 / 重载提示计时 / 分组排序 / 动作合并 / 展平 / 可切换计数 / 卡排序 / 预览）；编排在 `viewmodels/useOverlay.ts`；桥只经 `overlay/bridge.js` 专用口 |
| ② 编排唯一 | 面板阶段（`panelPhase`）、档位循环（`nextIndex`）、重载提示窗口（`RELOAD_HINT_MS` + `reloadHintActive`）、分组排序（`sortGroups`）、动作状态合并（`mergeActionState`）各只有一处；页面里没有任何判断分支 |
| ③ 领域不摸 OS | `domain/overlay.ts` **0 个 vue import、0 个桥引用、无 DOM**（纯函数，可直测） |
| ④ 端口 | 覆盖层专用最小桥 `overlay/bridge.js`：失败**不弹系统对话框**（会穿透游戏画面），错误只落成面板内一行提示；主界面 `lib/bridge` 不参与面板。全仓 4 处 `window.pywebview` 中 3 处是注释与真实端口实现，第 4 处就是这条专用口（有意保留并有注释说明） |
| ⑤ 边界有测试 | 5 个测试文件 **45 条全绿**：领域 17 / 面板状态 8 / 应用流 7 / 面板 7 / 入口 6 |
| 视觉 | `scripts/check_design_parity.py`：`overlay` 设计稿类覆盖率 **100%**、自造类 **0** |
| 产物 | `web/dist/overlay/overlay.html` **133,163 B**（独立单文件构建） |
| 结构树 | `web.overlay` 域 6 节点（页面装配 / 组件容器 + 10 组件 / 桥 / 入口 / 文案 / 样式）+ `web.domain.overlay` + `web.viewmodels.use-overlay` |


**主控补齐的共享设施**：`dialog.d.ts`（进度提示 / holdSeconds / 确认与错误框）；`lib/bridge.js` 补 `callQuiet`（轮询失败不再弹窗）；`.btn-danger` 描边随危险色；`tokens.css` 补 `--danger-contrast`；演示夹具补启动页三态场景；`ui_shots` 支持 `--tabs` 并修掉「只有 hash 不同 ⇒ 浏览器不重载」的截图 bug。

**本轮批准的语义变更**（主控拍板，非 lane 私自扩）：设置页保存后 600ms 合并刷新一次状态与依赖配置面板；商城搜索加 300ms 防抖（回车仍立刻搜）；辅助页「重新扫描」补 `refreshState`（原实现扫完界面不刷新）；商城 R18 档位晚到 config 时重拉（原实现第二次进页面才生效）。

### 前端接口层 / `api/`（#23，2026-12-11）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_api_module_layout.py` 13 条绿：mixin 只 import `usecases/session`；用例层不 import 接口层/适配器；适配器只 import 门面 |
| ② 编排唯一 | 预热 `state.WARM_UP_STEPS`（10 步，mixin 只 `getattr(self, "_warm_" + step)()` 派发）、保存 `settings.SAVE_STEPS`/`FOLLOW_UPS`、启动门禁 `preflight.launch_plan`、注入守卫 `preflight.guard_stage`（第 N/5 步）、强力修复 `diagnostics_ui.REPAIR_STEPS`、商城索引 `index_tasks.index_action` |
| ③ 领域不摸 OS | 反向验证 ① 变红即证；`usecases/session` 无 `os/subprocess/winreg/urllib` |
| ④ 端口由领域定 | `usecases/session/ports.py` 8 个方法（Observe 2 / State 3 / Clock 3）；`adapters/session_ports.py` 8 个；`api/__init__.py` 组合根懒建注入；mixin 无自造端口 |
| ⑤ 边界有测试 | 13 条守护（文件↔分层表 / 单文件 ≤700 / 判断总数上限 / 领域无 OS / 反向依赖 / 适配器零判断 / 端口实现完整 / 组合根注入唯一 / 187 公开方法名快照）；反向验证 3 条各变红一次 |
| 规模 | 16 mixin **8246 → 6948 行**、判断数 **1308 → 956（-352）**；`usecases/session/` 10 文件；适配器 76 行；组合根 81 行 |
| 回归 | downloads 157 / store 93 / library 184 / launch 262 / crash 113 / reshade-dlss 315 / components 151 / diagnostics 50 / selfupdate 93 / misc 93 / config 83 / architecture 178 |
| 死代码 | 无人调用用例函数 **0**；消掉 3 处重复实现（store 索引任务、archive_import 导入会话、mods.set_mod_kind 双定义） |
| 打桩迁移 | 预热顺序改断言 `WARM_UP_STEPS`；组件标签表迁 `components.COMPONENT_LABELS`；商城更新文案迁 `index_tasks.update_request` |
| 提交 | 19 个 `refactor:` 提交 + merge `b7adfb7d` |

### 崩溃监控与诊断 / `diagnostics.py`（#24，2026-12-11）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_diag_module_layout.py` 19 条绿：`diag/` 不 import `usecases`/`adapters`/门面、两包无环；领域只认 `diag.constants` |
| ② 编排唯一 | summary 段序只在 `bundle_summary.py`；`create_diagnostic_bundle` 只在 `bundle.py`；`zipfile` 只在 `diag/archive.py` |
| ③ 领域不摸 OS | `test_usecases_do_not_touch_os` + 跨域 import 禁令（15 个模块，连延迟 import 也禁） |
| ④ 端口由领域定 | 6 协议 **109 个方法**（Paths 15 / Files 37 / Processes 14 / Shell 1 / Archives 3 / Observe 39）；适配器 109 个一一对应 |
| ⑤ 边界有测试 | 19 条守护 + **17 条反向验证**各变红一次（其中一条首版漏检已修并复跑） |
| 规模 | `diagnostics.py` **3697 → 门面 327 行**；`diag/` 9 文件 1122 行；`usecases/diag/` 25 文件 3547 行；适配器 451 行 |
| 决策 | 5 个可变运行期状态名迁出（`_LAST_GAME_START` / `_MONITOR_THREAD` / `_ENV_REPORT_CACHE` / `_KERNEL32` / `_LAST_COMMAND_LINE_ERROR`），其余 113 个顶层名在门面同名可用 |
| 回归 | diagnostics 50 / architecture 184 / crash 113 / launch 262 / game 126 / components 151 / reshade-dlss 315 / library 184 |
| 提交 | 3 个提交（接口层拆包 / 领域与端口化 / 守护测试）+ merge `24890726` |

### 自检与完整性 / `initialize.py`（#26，2026-12-11）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_selfcheck_module_layout.py` 13 条绿；接口层不 import 用例/门面，用例层不 import 其它领域门面，包内无环 |
| ② 编排唯一 | `ensure_all` 顺序只写在 `usecases/selfcheck/orchestrate.py`；七条「必须排在 X 之前」的顺序注释原样搬走并被断言钉住 |
| ③ 领域不摸 OS | `test_usecases_do_not_touch_os` 绿（无 `os/subprocess/winreg/urllib`、无裸 `open()`） |
| ④ 端口由领域定 | 7 协议 **89 个方法**（Files 23 / Ini 9 / Pe 1 / Registry 2 / Packages 3 / Components 49 / Observe 2）；适配器 89 个 |
| ⑤ 边界有测试 | 13 条守护 + **10 条反向验证**各变红一次 |
| 规模 | `initialize.py` **3270 → 门面 250 行**；`selfcheck/` 7 文件 1039 行；`usecases/selfcheck/` 15 文件 3035 行；适配器 403 行 |
| 门面兼容 | 导出名 **79 → 79 逐名一致** |
| 回归 | game 126 / architecture 178；受波及的 components / crash / launch / reshade-dlss / selfupdate 合计 1060 全绿 |
| 提交 | 1 个原子提交（拆包不可分割）+ merge `42408225` |

### Mod 库与控制器生成 / `core.py`（#27，2026-12-11）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_library_module_layout.py` 13 条绿；`mods/` 不 import 用例/适配器/门面，包内无环；领域只认纯数据/纯解析 |
| ② 编排唯一 | 控制器生成顺序、`prepare_runtime` 的扫描→补丁→生成→体检、热键改写/备份顺序各只有一处 |
| ③ 领域不摸 OS | 无 `os/subprocess/winreg/urllib`；另加「领域不许裸 `open()/read_text()/write_text()`」守护 |
| ④ 端口由领域定 | 5 协议 **28 个方法**（Files 14 / Ini 8 / Characters 3 / Patches 1 / Observe 2）；适配器 28 个 |
| ⑤ 边界有测试 | 13 条守护 + 3 条反向验证（其中「接口层反向 import」首版漏检，捕获规则修好后变红） |
| 规模 | `core.py` **2860 → 门面 353 行**；`mods/` 10 文件 1370 行；`usecases/library/` 13 文件 2134 行；适配器 153 行 |
| 门面兼容 | 导出名 **164 → 164 逐字一致**（`__dir__` 只返回对外面，内部别名过滤） |
| 回归 | library 184 / architecture 178 / activation 53 / store 93 / launch 262 |
| 提交 | 4 个提交 + merge `1db5b706` |

### 四卡合并回归与构建（2026-12-11 统一收尾）

| 项 | 结果 |
| --- | --- |
| 全量后端 | `python scripts/run_tests.py tests --serial --attempts 1` → **2030 passed** |
| 前端 | vitest **164 passed**（23 个测试文件） |
| 结构树 | 四域重建并合并；`validate` **0 error**（438 模块 / 393 叶子 / 733 API / 964 依赖 / 深度 6）；`build` + `render` 成功；`sync_structure.py` 同步 **482 个文件** |
| 构建 | `python scripts\build_release.py --no-push` → **2.0.0-beta.13**；完整版 24,955,407 B / Lite 24,767,443 B，EXIT=0 |
| 顺带修的真缺陷 ① | `.gitignore` 的 `_*.py` 把源码包的 `__init__.py` 全部排除出仓库（9 个），干净检出缺 `api/__init__.py` ⇒ `tests/conftest.py` autouse fixture 报错、整棵树测试 ERROR。统一放行 `!endfieldmodcontroller/**/__init__.py` 并入库 9 个（仓库内 17 个包初始化文件） |
| 顺带修的真缺陷 ② | 角色别名表两处回归：紧凑别名去重改按 `(折叠别名, 角色)` 保留多角色（官网表男女管理员共享别名，原先先到先得会把女管理员误判成男管理员）；门面角色缓存只认「清空」语义（monkeypatch undo 会把陈旧列表写回门面，全量跑时 `Endministrator (F)` 认不出） |
| 提交 | 四个 merge 提交 + 结构树 + 版本号推进 + 上述两处修复 |



### 展示校准（设计基准，前置）#58（2026-12-11）

| 判据 | 证据 |
| --- | --- |
| 结构说明书 + 硬约束 | `docs/dev/前端设计基准.md`：产品气质、外壳与 Mod 库页结构（ASCII 布局）、L0 冻结清单、锚点表、状态矩阵、交互规则、硬约束、令牌缺口、交付格式 |
| 同结构不同视觉的方案 | `frontend/design-ref/scheme-a/`（Sonnet 定稿，已入库）：README（令牌表 + 组件规格 + 8 配色风险）、tokens.css、components.css、preview.html（5 个视图态、离线可跑） |
| 固化为令牌 + 组件库 | `frontend/src/styles/`：tokens.css（方案 A 令牌 + 8 套配色）、components.css（组件层 + 设计稿页面骨架层原样搬入）、base.css（全局元素 + 扫描线 + 焦点环） |
| 视觉规则说明 + 看图审清单 | 同上文档八、九两节（协作分工 / 工程约定）；评审判据 8 条在文档第二节 |
| 不接真实桥接 | design-ref 的 preview.html 是静态页；主工程样式层不含任何桥接代码 |
| 验收 | 10 套配色 × 5 状态截图（`_tmp/ui-shots/`，不入库）；主工程 `vitest` 188 通过、两套产物构建正常 |
| 规则沉淀 | 设计方只做静态页面、不改主工程代码；子代理不许对 git 做写操作；子代理异常退出就继续（那一轮已写进重构期的 skill，合回 main 后随 skill 一并删除） |

### 主界面骨架 + Mod 库页（2026-12-11，两张卡同一批交付）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 视图（App.vue / ModLibraryPage.vue 只装配）→ 视图模型（useAnnouncements / useDownloadsBadge / useCrashWatch / useModLibrary）→ 领域（domain/announce、format、menu-placement、modlib、theme、types）→ 端口（lib/bridge：BridgePort + pywebview/mock + 组合根）。ESLint 拦「视图/视图模型 import 端口实现」「领域 import vue/lib」，`tests/architecture/test_frontend_bridge_boundary.py` 拦裸 `window.pywebview` |
| ② 编排唯一 | 封面串行队列、⋯ 菜单定位与动作、公告消费、下载徽标轮询、崩溃轮询各只有一处（都在视图模型）；启动顺序只在外壳 `onMounted` 一处；主题归一与白名单只在 `domain/theme` |
| ③ 领域不摸 OS | 前端领域层是纯函数（无 DOM / 无 Node API）；主题白名单、分组过滤、菜单几何、单位格式化都可直接单测 |
| ④ 端口由领域声明 | `lib/bridge/ports.ts` 声明 BridgePort（ready / waitReady / invoke / reportError），真实实现 pywebview、模拟实现夹具，组合根按编译期常量 `__UI_DEMO__` 选；方法名类型由后端接口层生成（188 个） |
| ⑤ 边界有测试 | 前端 188 条（领域纯函数 24 条边界、导航 2、引导落点 4、菜单动作 19、自更新 9、加载态 7、KeepAlive 5 …）；架构守护：桥接边界、桥接类型漂移、主题白名单三处一致 |
| 规模 | 外壳 script 31.7k → 18.6k 字符（崩溃 266 行、公告 90 行、徽标 30 行搬出，未计后续继续精简）；Mod 库页 script 38.7k → 9.9k 字符 |
| 产品调整 | 前端移除「生成控制器」（生成走启动 `stage_and_prepare` + 切开关 600ms `apply_selection`）；角色视图去掉冗余图示滑块；卡片黄标判据改 `m.char_confidence`（原 `confidence` 后端没有，判据永不生效） |
| 视觉 | 照 `frontend/design-ref/scheme-a` 落地；设计稿 `<style>` 的页面骨架层原样搬进 `styles/components.css`（不再自己拼）；10 套配色 × 5 状态截图在 `_tmp/ui-shots/landed-full`（不入库） |
| 遗留 | `useCrashWatch.ts` 是从 App.vue 原样搬迁（后端返回是 dict[str, Any]），逐处类型化留待下轮；启动/导航/拖放仍在外壳 `onMounted`（属外壳编排，单一位置） |
### 组件与资产、配置与路径、Mod 商城与下载队列、游戏目录审计与还原（#30–#33）

- 组件与资产：专用回归 135 项通过，覆盖清单来源、展开顺序、互斥、原子落位及门面。架构守护反向验证 3 项。
- 配置与路径：配置与架构联合回归 250 项通过，乳摇接线回归 27 项通过。保留配置字段顺序、脏标记与历史迁移入口。
- Mod 商城与下载队列：商城及架构联合回归 116 项通过，反向验证 4 项。商城与头像共用图片并发闸，下载继续交给现有队列。
- 游戏目录审计与还原：20 项行为用例、19 项架构用例通过，反向验证 3 项。覆盖旧备份、预演、越界检查及启动净化条件。
- 合并回归：`python scripts/run_tests.py tests --serial --attempts 1` 后端 1972 项、前端 164 项通过。结构树 356 节点、567 API、922 条依赖，校验 0 错误（140 条警告都是既有噪音：叶子无接口、叶子过粗、容器缺布局）。
- 结构树清理：配置的退役标记「数据根自愈」已删，19 条入边改指配置门面，`changes/` 里对它的引用一并清掉，指向已废弃模块的违规警告清零。
- 构建：`python scripts/build_release.py --no-push` 通过，版本推进到 2.0.0-beta.12，两版离线包已生成（XXMI-Libs 组件表补到 v1.4.5）。

### ReShade 部署与探测 / `reshade_integration.py`（2026-12-07）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_reshade_module_layout.py` 15 条绿：`reshade/`（接口）不 import `usecases`/`adapters`/门面、包内无环；`usecases/reshade/` 只允许 import 纯数据 `reshade.constants`、数据模型 `config` 与同层兄弟 |
| ② 编排唯一 | 顺序只写在 `usecases/reshade/`：`panel`（底座要不要注入 → 面板能落哪 → 部署 → 写 panel_info）、`detect`（配置 → XXMI 生效目录 → 启动器推断 → 日志 → 扫盘五条路的顺序）、`deploy`（读清单 → 逐文件装/备份 → 写清单）、`safe_mode`（记原状 → 停代理 → 换 d3d12 → 收编 dll → 改全局 → 还回去）、`injection`（分类 → 按类停车 → 清单 → 还原）；门面 1987 → **373 行**，只剩 re-export 与 `_ports()` 注入 |
| ③ 领域不摸 OS | `grep -rn "import os\|subprocess\|winreg\|urllib" endfieldmodcontroller/usecases/reshade` 无输出；`shutil.copy2`/`Path.rename`/`os.path.normcase`/`os.environ` 全部下沉到 `reshade/files.py`、`reshade/layout.py` 与适配器的 `Environment` |
| ④ 端口由领域定 | `usecases/reshade/ports.py` 声明 4 个 Protocol（Files 20 / Layout 5 / Environment 9 / Observe 1 = **35 个方法**）；`adapters/reshade_ports.py`（174 行）逐个薄转发；门面 `_ports()` 注入。`test_every_port_method_is_implemented` / `test_composition_root_injects_a_full_port_set` 按 AST 比对 |
| ⑤ 边界有测试 | 新增 `tests/architecture/test_reshade_module_layout.py`（15 条）+ `tests/reshade-dlss/test_reshade_usecases.py`（17 条行为：Lite/总闸/两开关都关的底座判定、takeover 三条拒绝理由、overlay 承载时**一个文件都不写**、ini 字体三条规则、第一人称只认自己那段、Apps 往返、唯一名后缀还原）；`tests/support/fakes.py` 增加 `fake_reshade_ports`（从 Protocol 生成） |
| 反向验证 | **3/3 各变红一次并还原**：往 `usecases/reshade/deploy.py` 塞 `import os` → 1 failed；往 `reshade/files.py` 塞 `from ..usecases.reshade import deploy` → 1 failed；删 `FilesAdapter.read_tail` → 2 failed（端口未实现 / 注入缺方法）。还原后 15 passed |
| 回归 | `python scripts/run_tests.py tests --serial` → **1854 passed**；前端 vitest **164 passed**；`architecture` 102、`reshade-dlss` 315、`game` 106 单独各跑一遍 |
| 打桩点复核 | 2 处迁移到运行时真正取用的符号：`tests/game/test_optiscaler_and_clean.py` 的 `system_module_differs` 改打 `usecases.reshade.injection`；`tests/reshade-dlss/test_reshade_download.py` 的 `_find_7z` / `_download_setup` / `subprocess` 改打 `endfieldmodcontroller.reshade.download`。**门面 `built_addon_path` 打桩仍然生效**（它是接口层原语、由组合根注入），并有守护用例钉住 |
| 规模 | `reshade_integration.py` 1987 行 / 64 定义 → `reshade/` 4 模块（constants 123 / download 138 / files 127 / layout 162 = 550 行）+ `usecases/reshade/` 9 模块（ports 123 / paths 37 / ini_rules 110 / reshade_ini 86 / panel 261 / detect 307 / deploy 251 / safe_mode 367 / injection 464 = 2006 行）+ `adapters/reshade_ports.py` 174 行 + 门面 373 行 |
| 顺带修的真缺陷 | `.gitignore` 的 `_*.py` 把**所有 `__init__.py`** 排除出仓库（既有包靠命名空间包侥幸运行）。`reshade/` 必须在 `__init__.py` 转发 `download` 的公开名（`api/mixins/plugins.py` 的默认参数在**导入时**就要 `reshade.DEFAULT_VERSION`），否则 clone 后一启动就 AttributeError ⇒ 加两条例外并入库 |
| 测试组映射 | `scripts/run_tests.py` 的 `reshade-dlss` 组补 `reshade/`、`usecases/reshade/`、`adapters/reshade_ports.py`（否则 `--changed` 会因挑出 0 个测试而返回 1） |
| 结构树 | `backend.game` 下 5 个「职责节点」（panel / detect / reshade-deploy / safe-mode / injection-audit，各自只是同一文件的行区间）**删除**，新建 **`backend.reshade` 域 18 个节点 = 根容器 1 + 接口层容器 1 + 用例层容器 1 + 门面 1 + 适配器 1 + 接口层 4 + 用例层 9**，一文件一节点；31 条外部入边改指新门面，`backend.game` 的渲染布局清掉 5 个悬空 id；`validate` **0 error**（284 模块 / 256 叶子 / 503 API / 792 依赖 / 深度 5） |
| 构建（≠ 发版） | `python scripts\\build_release.py --no-push --skip-version-table-check --skip-official-candidates-check` → **2.0.0-beta.10**，完整版 24,487,108 B / Lite 24,298,956 B，`EXIT=0`。⚠️ 首个不带跳过参数的构建被**上游版本表**拦住（`XXMI-Libs` 表 v1.4.4 / 上游 v1.4.5），与本次重构无关；重构期用离线参数，发版前仍需先更新表 + 重打离线包 |
| 提交 | `1e3bb121` 版本号推进（构建产物，单独提交）+ `a0fe66bd` 分层（接口/用例/端口/组合根/打桩迁移/组映射）+ `f961bec0` 守护与行为测试 + 结构树与本文档同批 |

### DLSS5 组件 / `dlss5_fetcher.py`（2026-12-06，卡 #44）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_dlss5_module_layout.py` 11 条绿：`dlss5/`（接口）不 import `usecases`/`adapters`/门面、包内无环；`usecases/dlss5/` 只允许 import 纯数据 `dlss5.constants`、纯解析 `version`、数据模型 `config` 与同层兄弟 |
| ② 编排唯一 | 顺序只写在 `usecases/dlss5/`：`install.py`（四个安装器各自的"查离线/上游 → 已最新退出 → 下载解包挑成员 → 校验 → 原子替换 → 记 marker"）、`versions.py`（检查更新）、`batch.py`（一键装全部的重试）；`dlss5_fetcher.py` 730 → **163 行**，只剩常量/清单 re-export + 11 个注入端口的 wrapper |
| ③ 领域不摸 OS | `grep -rn "^import os\|subprocess\|winreg\|urllib" endfieldmodcontroller/usecases/dlss5` 无输出；`tempfile`/`os.replace`/`os.getpid` 下沉到 `dlss5/files.py` 与 `dlss5/archives.py`，`zipfile.BadZipFile` 在接口层翻译成 `ArchiveError(OSError)`，用例层一律 `except OSError`（`URLError ⊂ OSError`，判据与原代码等价） |
| ④ 端口由领域定 | `usecases/dlss5/ports.py` 声明 7 个 Protocol（Files / Archives / Upstream / Sources / Runtime / Environment / Batches，共 29 个方法）；`adapters/dlss5_ports.py`（166 行）逐个薄转发；门面 `_build_ports()` 注入。`test_every_port_method_is_implemented` / `test_composition_root_injects_a_full_port_set` 按 AST 比对 |
| ⑤ 边界有测试 | 新增 `tests/architecture/test_dlss5_module_layout.py`（11 条）+ `tests/reshade-dlss/test_dlss5_usecases.py`（6 条行为：缺文件判据、可选运行库不补、Lite 全空、挑资产、已最新不下载、失败项重试后如实报失败）；`tests/support/fakes.py` 增加 `fake_dlss5_ports`（从 Protocol 生成） |
| 反向验证 | **3/3 各变红一次并还原**：往 `usecases/dlss5/install.py` 塞 `import os` → 2 failed（本守护 + `test_arch_layering`）；往 `dlss5/files.py` 塞 `from ..usecases.dlss5 import catalog` → 1 failed（`files.py -> ['usecases.dlss5']`）；删 `FilesAdapter.read_marker` → 2 failed（端口未实现 / 注入缺方法）。还原后 11 passed |
| 回归 | `python scripts/run_tests.py tests --serial` → **1839 passed**（重构前 1822 + 新增 17；串行）；前端 vitest **164 passed**；`reshade-dlss` 组 292 passed、`architecture` 组 76 passed 单独各跑一遍 |
| 打桩点复核 | 5 个测试文件的旧打桩全部仍生效，无需迁移：`dependencies._http_get`（接口层按模块属性调用）、门面 `COMPONENTS / check_updates / component_report / reshade_latest_version`（调用方读的也是门面属性） |
| 规模 | `dlss5_fetcher.py` 730 行 / 34 定义 → `dlss5/` 6 模块（constants 44 / files 102 / archives 52 / upstream 70 / sources 29 / runtime 36 = 333 行）+ `usecases/dlss5/` 7 模块（ports 120 / catalog 95 / plan 53 / state 73 / versions 66 / install 306 / batch 59 = 772 行）+ `adapters/dlss5_ports.py` 166 行 + 门面 163 行 |
| 测试组映射 | `scripts/run_tests.py` 的 `reshade-dlss` 组补 `dlss5/`、`usecases/dlss5/`、`adapters/dlss5_ports.py`（否则 `--changed` 会因挑出 0 个测试而返回 1） |
| 结构树 | `components.dlss5`（叶子）→ `backend.dlss5`（容器，保 uid `b1d11007`，级联改写 4 处入边：`api / api.deps / selfcheck / selfcheck.mods`）→ **18 个节点 = 门面 1 + 适配器 1 + 接口层容器 1 + 接口层 6 + 用例层容器 1 + 用例层 7 + 根容器 1**，一文件一节点、每个叶子带真实 source 与 deps；三个容器写了布局与阅读导语；`validate` **0 error**（271 模块 / 246 叶子 / 502 API / 765 依赖 / 深度 5）；`sync_structure.py` 同步 298 文件 |
| 构建（≠ 发版） | `python scripts\\build_release.py --no-push` → **2.0.0-beta.8**，完整版 24,449,631 B / Lite 24,261,079 B，两版 dist 与 modtest 的 exe sha256 核对一致，`EXIT=0` |
| 提交 | `dc0cb61d` 版本号推进（构建产物，单独提交）+ `417a38cb` 分层（接口/用例/端口/组合根，含组映射）+ `a224b816` 守护与行为测试 + `568e83c7` 本文件与结构树 + `612106d3` 结构树指纹修正（version.py 随构建推进、适配器 source 行区间）。**拆包与分层在同一提交**：旧文件被门面整体替换（`dlss5_fetcher.py` 730 → 163），没有"只挪不改"的中间态可提交 |
| API 归属 | 对外 API 键**登记在实现模块**（`usecases/state` 的 `component_report` / `downloadable_file_names`、`usecases/versions` 的 `check_updates`），门面用 `to_api` 把三条边钉到具体 API 行（dep 765 → 768）；门面只留 `install` 一个公开入口键 |
| 残留 | 3 条 `api/leaf-empty` warning：`interface.constants`（纯数据）、`usecases.ports`（Protocol 容器）本来就无对外接口；`usecases.batch.ensure_all` 与既有 `components.assets-ensure.ensure_all` **同名冲突**（normify 的 `apiKey` = `protocol:path` 且全项目唯一，见 `dsh-normify/src/engine/validate.ts:185`），只能二选一 —— 保持既有节点登记，新节点避让 |

### 测试套件 / `tests/`（2026-12-06）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 228 个测试文件按被测对象进 16 组（`tests/architecture|launch|crash|diagnostics|library|activation|components|downloads|reshade-dlss|store|frontend|config|game|selfupdate|tools|misc`）+ `tests/support/`（辅助，不收集）。`tests/architecture/test_tests_layering.py` 四条绿：只有 architecture 允许断言源码形态（30 个历史文件白名单，只许缩小）、非守护组不 import `adapters/`、无 unittest 风格残留、测试文件名全局唯一 |
| ② 编排唯一 | `scripts/run_tests.py` 是唯一入口：全量 / `--group <组>` / `--changed`（组映射 + 内容引用 + 后端改动带守护）/ 偶发重试。`pytest.ini` 固定 rootdir 与 `--strict-markers`。`--changed` 防假绿：改动落在源码路径却挑出 0 个测试 ⇒ 返回 1 |
| ③ 领域不摸 OS（测试侧对应） | 领域测试注入假端口：`tests/support/fakes.py` 的 `fake_crash_ports` / `fake_launch_ports` 按 `usecases/ports.py`、`usecases/crash/ports.py` 的 Protocol 生成整组桩（默认值按返回注解推导、记录调用、可关键字覆盖）。示范：`tests/crash/test_gpu_driver_crash.py` 不再 monkeypatch `_crash_verdict`/`_crash_advice`，直调 `usecases.crash.advice.crash_advice(ports, ...)` |
| ④ 端口由领域定 | 假的端口集**从领域声明的 Protocol 生成**（`typing.get_type_hints` 解析 `ports.py` 的字符串注解），不是手抄方法名；未登记的方法名直接报错。收口后接口层测试仍 monkeypatch（那是它的职责），领域层测试一律注入 |
| ⑤ 边界有测试 | `test_tests_layering.py` 4 条；**反向验证 4/4**：在 `tests/misc/test_alerts.py` 里依次注入"读 `config.py` 断言源码"、"import `adapters`"、"`import unittest`"，并复制出 `tests/frontend/test_alerts.py` 造重名 —— 每条各变红一次，还原后 4 passed |
| 风格统一 | 41 个 `unittest.TestCase` 文件改成 pytest 函数式（`setUp/tearDown/helper/类属性` 收进 `_Env_X` + fixture；assert 全量映射；`subTest` 内联；`skipUnless` → fixture 内 `pytest.skip`）；删掉 51 个 `__main__` 自跑块（46 个 `unittest.main` + 5 个 `pytest.main`） |
| 回归 | `python scripts/run_tests.py tests --serial` → **1880 passed**（1876 + 新增 4 条守护；subTest 内联后 subtests 归零）；`pyflakes` 对新增/改动文件 0 报错；结构树 `validate` **0 error**（227 模块，含新增 `tests.support`） |
| 审计 | `docs/dev/测试审计.md`：断言源码形态 35 文件（5 在 architecture + 30 白名单）、弱断言 3 处**复核全部有效**、`assert True` 与同义反复 0 —— **没有必须删除的假测试** |
| 看板 | #55 `test: 测试套件` **已关闭**（证据在卡上留言）：`SOURCE_ASSERT_LEGACY` 30→0；余下"crash/launch 用例换成注入假端口"作为新工作面另起，不阻塞本对象 |
| 提交 | `aff33cb3` 规范与配置 + `f798435c` 目录化（含 .gitignore 两处误伤）+ `142f9028` 结构树 tests 子树重建 + `ad0c00e9` 风格统一 + `839076c1` 假端口与守护 + `2cf0e1e5` 审计 |

### 崩溃判定与证据 / `crashwatch.py`（2026-12-06）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/test_crash_module_layout.py::test_interface_does_not_import_usecases_or_facade` / `test_usecases_only_touch_crash_constants` 绿；`crash/`（接口）不 import `usecases`/`adapters`/门面，`usecases/crash/` 只允许 import 纯数据的 `crash.constants` |
| ② 编排唯一 | 顺序只写在 `usecases/crash/`：`evidence.py`（现场装配）、`bundle.py`（包）、`watch.py`（监视循环 + 退出后统一取证）、`report.py`（报告落盘）；`crashwatch.py` 313 行只剩组合根 + re-export。顺带消掉一处**重复编排**：`start_watch` 与 `on_game_exit` 原先各记一次 `phase="game-exited"`（同一时刻两张照片），现在只留 `on_game_exit` 一处 |
| ③ 领域不摸 OS | `tests/test_arch_layering.py::test_usecases_do_not_touch_os` 覆盖到 `usecases/crash/`；`grep -rn "^import os\|subprocess\|winreg\|urllib" endfieldmodcontroller/usecases/crash` 无输出（`os.path.basename` 已换成 `Path(...).name`） |
| ④ 端口由领域定 | `usecases/crash/ports.py` 声明 9 个 Protocol（Paths / Processes / Evidence / Samples / Memory / Failures / Reports / Diagnostics / Log，共 60 个方法）；`adapters/crash_ports.py` 逐个薄转发到 `crash/*`；`crashwatch.py` 组合根 `build_ports()` 注入。`test_every_port_method_is_implemented` / `test_composition_root_injects_a_full_port_set` / `test_facade_wrappers_inject_ports` 按 AST 比对 |
| ⑤ 边界有测试 | 新增 `tests/test_crash_module_layout.py`（10 个用例：文件↔分层表、单文件 ≤700 行、接口包无环、依赖方向、端口实现完整、组合根注入、门面同一对象）+ `test_arch_layering.py` 增加用例。反向验证三项各变红一次（已还原）：`usecases/crash/verdict.py` 塞 `import os`、`crash/paths.py` 塞 `from ...usecases.crash import ports`、删掉 `EvidenceAdapter.wer_crash_modules` |
| 回归 | `python scripts/run_tests.py tests --serial` → **1876 passed, 49 subtests**（拆前 1865 + 新增 11 个守护用例）；结构树 `validate` **0 error**（226 模块 / 479 API / 836 依赖） |
| 规模 | `crashwatch.py` 3461 行 / 90 个定义 → `crash/` 26 个模块（读/写原语与观测整装）+ `usecases/crash/` 15 个模块（顺序 + 判断）+ `adapters/crash_ports.py` + 门面 313 行（132 个导出名，其中 24 个注入 wrapper） |
| 提交 | `10d80e31` 拆包（纯移动）+ `2d87ae4f` 分层（用例/端口/组合根）+ `0996f084` 守护测试 + 结构树/文档 |
### 一键启动 / `launch/`（2026-12-06）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/test_arch_layering.py` 前三用例绿：`usecases/` 不 import `launch/adapters/api`、`adapters/` 不 import `usecases`、`sequence.py` 不碰 `procs/spawn/fs` 与 `os` |
| ② 编排唯一 | `launch/sequence.py` 616 → 46 行（组合根，只注入端口）；启动顺序只存在于 `usecases/bootstrap.py` 的 `launch()` / `launch_official_gui()` |
| ③ 领域不摸 OS | `grep -rn "import os\|subprocess\|winreg\|urllib" endfieldmodcontroller/usecases` 无输出 |
| ④ 端口由领域定 | `usecases/ports.py` 声明 5 个 Protocol（Processes / Environment / Files / ThirdParty / Observe）；`adapters/launch_ports.py` 实现 + `build_ports()`；组合根注入，测试第 4/5 条按 AST 比对方法集 |
| ⑤ 边界有测试 | `tests/test_arch_layering.py` 6 个用例；反向验证：往 `usecases/bootstrap.py` 塞 `import os`、往适配器塞 `from ..usecases import ports`，对应用例各变红一次（已还原） |
| 回归 | `python scripts/run_tests.py tests --serial` → **1861 passed, 49 subtests**；结构树 `validate` **0 error**（210 模块） |
| 真机验证 | 2026-12-06 维护者用 `2.0.0-beta.2`（modtest 里的完整版 + Lite）实测一键启动：**没问题** |
| 提交 | `dce82713` 重构（行为不变）+ `41b38ed4` 守护测试 + 结构树/文档 |

### 多线下载器 / `fastnet.py`（2026-12-06）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | `tests/architecture/test_net_module_layout.py` 11 条绿：`net/` 不 import `usecases`/`adapters`/门面、包内无环；`usecases/net/` 只允许 import 纯数据 `net.constants` 与纯解析 `net.urls`（其余一律端口） |
| ② 编排唯一 | 顺序只写在三处：`usecases/net/transfer.py`（轮哪条线路 + 慢直连回退）、`attempt.py`（一条线路上：探测 → 假包判死 → 已存在 → 续传/单连接/试用并发 → 统一校验落位）、`fetch.py`（小内容多线路回退）；`fastnet.py` 238 行只剩兼容面 + 8 个注入端口的 wrapper |
| ③ 领域不摸 OS | `usecases/net/` 无 `os/subprocess/winreg/urllib`（守护 + grep 双证）；原先 `attempt`/`fetch` 里的 `urllib.error.URLError/HTTPError` 已下沉：`net/http.py:read_body` + `net.constants.HttpStatusError`（`URLError ⊂ OSError`，判据不变） |
| ④ 端口由领域定 | `usecases/net/ports.py` 声明 6 个 Protocol（Http / Pacing / Transfers / Files / Lines / Environment，共 40 个方法）；`adapters/net_ports.py` 逐个薄转发到 `net/*`（零判断，AST 比对实现完整）；`fastnet.py` 的 `_build_ports()` 注入 |
| ⑤ 边界有测试 | `test_net_module_layout.py` 11 条（文件↔分层表、单文件 ≤700 行、领域无 OS、依赖方向、接口包无环、端口实现完整、组合根注入、适配器无判断、门面 wrapper 注入、门面同对象与导出完整）；**反向验证 3/3**：注入 `import os`、注入 `from ...usecases import state`、删 `EnvironmentAdapter.host_of` 各变红一次（exit 4/4/1），还原后 3 次 `1 passed` |
| 规模 | `fastnet.py` 2256 行 / 62 定义 → `net/` 13 模块（constants / env / files / http / lines_cache / locks / log / pacing / parallel / parts / sequential / urls + `__init__`）+ `usecases/net/` 11 模块（attempt / fetch / gate / lines / log / payload / ports / settle / state / transfer + `__init__`）+ `adapters/net_ports.py` 221 行 + 门面 238 行 |
| 测试迁移 | 12 个测试文件、约 40 处打桩点改指新家（`net.http._open` / `net.http.probe` / `net.sequential._download_sequential` / `net.pacing._stall_window` / `net.lines_cache.load` / `net.env.get_proxy` / `usecases.net.lines._line_blocked` / `usecases.net.gate._parallel_gate` / `usecases.net.attempt.attempt_line`）；token 打桩改直写 `_TOKEN_CACHE`（与门面同一 list 对象）+ autouse 恢复；3 处 `inspect.getsource/signature` 改指 `usecases.net.transfer.download_file` / `usecases.net.attempt.attempt_line` |
| 回归 | `python scripts/run_tests.py tests --serial` → **1822 passed**（串行）+ 前端 vitest **164 passed**；`pyflakes` 对 `net/`、`usecases/net/`、`adapters/net_ports.py`、`fastnet.py` 0 报错；结构树 `validate` **0 error**（231 模块 / 477 API / 701 依赖） |
| 结构树 | **同日返工过一次**（首版把 22 个文件压成 2 个盒子，`deps=0`、图上无信息，被用户当场指出）：现为 `backend.download` 域 **27 个节点 = 门面与组合根 1 + 用例层 10 + 端口实现 1 + 接口层 12**，**一个文件一个节点**、每个带真实 deps；`components.fastnet` 已 `module_move` 成 `backend.download` 并级联改写 6 处外部 deps；`validate` 0 error（254 模块 / 232 叶子 / 474 API / 735 依赖 / 深度 5），`sync_structure.py` 同步 278 文件 |
| 真机验证 | 2026-12-06 重构后实跑两条真实链路（脚本调 `fastnet.download`，非模拟）：**GitHub** `EndfieldModController-Lite.exe` 22.92 MB → 直连不可用转 `gh.monlor.com`、探测 0.42 MB/s 触发 14 连接抢块，**36.07 s / 0.64 MB/s / 0 重试**，落位 24,032,760 B 与远端一致（`resumed_from=1048576`：探测阶段那 1 MB 被续用、没白下）；**GameBanana** `dl/1820618` 6.6 MB → 源层面判「按连接数限流」走单连接，60 s 下 0.84 MB（0.014 MB/s），**没有误开并发**（与「香蕉网分块慢 15 倍」的既有判据一致）。两条分支都与重构前设计一致 |
| 提交 | `3ed0c3a1`（拆包 + 分层 + 端口 + 测试迁移 + 结构守护）+ 结构树与本文档同批提交 |

## 看板（Issues 即看板）

- 一张卡 = 本表一个对象，共 33 张（#22 ~ #54）。标题 = 前缀 + **中文模块名**（如 `backend: 一键启动`），不要用文件名。
- **没有 label**：仓库里不存在 `refactor` / `status:*` 这类标签，进度不要按 label 看。
- 找卡：Issues 里按标题前缀认，不加 label 过滤 —— `https://github.com/jing-hy/EndfieldModController/issues?q=is%3Aissue`
- 卡与表分工：状态只在表里改；卡上写证据与讨论。两者不一致时，**以表为准**。

## 维护规则

- 开工：把一行改 `doing`；收工改 `done` 并把证据写进「五、完成证据」。**同一时间只允许一个 doing。**
- 只改**状态**与**证据**；填不出证据不许写 `done`（宁可留 `doing`）。
- 新增对象（新文件长大到阈值、新文档）就加一行；删除文件就删行。

### 乳摇 / 程序自更新 / 组件更新与修复备份 / 依赖清单与下载（#37 #41 #42 #43，2026-12-12 第二轮）

> 四路并行（经许可例外），各在独立 worktree 分支；主控负责审 diff、合并、接线、结构树与构建。

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 四域各一套 AST 守护全绿（乳摇 17 / 自更新 18 / 组件更新 16 / 依赖 13 条）：接口层不 import 用例层与适配器、包内无环、用例层只认识纯数据与同层兄弟、适配器零判断、组合根注入完整、门面导出快照 |
| ② 编排唯一 | 乳摇注入顺序只在 `usecases/sbm/inject.py`（部署只在 `deploy.py`）；自更新替换顺序只在 `usecases/appupdate/apply.py`；组件更新的一键四态判断从接口层搬进 `usecases/componentupdate/batch.py`；依赖批量重试与落位判据各一处 |
| ③ 领域不摸 OS | 四个用例层包的 `os/subprocess/winreg/urllib` 与裸 `open()` 均为 0（反向验证各塞一次变红）：进程、线程、睡眠、文件原语全在接口层与适配器 |
| ④ 端口由领域声明 | 乳摇 9 端口、自更新 7 端口、组件更新 7 端口（含跨域安装器）、依赖 3 端口；适配器逐个薄转发，门面 `build_ports()` 注入；乳摇另有 `build_ports_with_hooks` 把两个既有打桩点（`_assets_root` / `_download_official`）钉进端口，旧 patch 全部仍生效 |
| ⑤ 边界有测试 | 新增守护 64 条 + 行为用例 43 条；**反向验证 15 条各自变红一次并还原**（依赖 5 / 自更新 3 / 组件更新 4 / 乳摇 3：塞 `import os`、塞反向 import、删一个端口方法、把四态判断搬回接口层） |
| 乳摇行为变更 | 只剩「控制器直接注入」一条路：不再铺 loader proxy、不再往 XXMI 注入库列 `sbm.dll`；拉起 XXMI 之后（含「XXMI 已在运行」分支）在进程监视同一处启动后台等待 → 等游戏进程 → 等 `GameAssembly.dll` 就绪（IL2CPP 插件不重试，太早注入会自我禁用）→ 进程里已有就跳过 → 远程线程 `LoadLibraryW` → 轮询插件自报状态（`CONFIG_LOADED` / `HOOKS_INSTALLED` / `DISABLED_SAFE`）；失败只记日志与状态，绝不拦启动。`injector.py` 补了只读的「枚举目标进程已加载模块」（+69 行，不改既有行为） |
| 乳摇退役项 | `secondary_motion_dll` 一次性清空并打标记（不再有「往哪放」的开关）；跨目录数据同步整段删除（数据根回游戏目录）；`launch/importers.py` 里重复的「部署注入库 DLL」删除（部署只留自检一处）；`filewatch` 的游戏目录 loader 只挂 Poser 名下；`sbm_data_sync` 改用门面公开路径函数 |
| 语义变更（主控拍板） | ① 乳摇工具目录缺失时**仍用随包 assets 部署**插件本体与数据（原文是「只跳过」）；理由：直接注入的前提是 DLL 与数据在位，乳摇管理器只是可选本体。② 同一模块重复注入是幂等的（Windows 只加引用计数），状态文案区分「已由 loader 加载 / 已由控制器注入」。③ 门面公开名 `tool_dir` 改为转调打桩点 `_tool_dir`（否则按旧名打桩的测试会读到真实工具目录） |
| 规模 | 乳摇 919 → 门面 185；自更新 833 → 175；组件更新 771 → 157；依赖 768 → 144。产品代码单文件最大 325 行（乳摇适配器），无一超过 700 行阈值 |
| 回归 | 后端全量 **2222 passed**（重构前 2109）；`architecture` 368、`reshade-dlss` 334、`launch` 268、`components` 171、`selfupdate` 101、`config` 85、`game` 117 分组各跑过 |
| 结构树 | 四个新域（乳摇 / 自更新 / 组件更新 / 依赖下载）按分层建 84 个节点；删 6 个旧叶子（`game.jiggle`、`upkeep.self-update`、`upkeep.component-updates`、`components.manifest/install/download`），**28 条入边改指四个新门面**，`changes/` 里 7 处旧 id 与 3 份渲染布局同步清理，13 个空 API 叶子补齐真实符号；`validate` **0 error**（739 模块 / 644 叶子 / 955 API / 1141 依赖），警告 **227 条 < 重构前 272 条** |
| 构建（≠ 发版） | `python scripts/build_release.py --no-push --skip-version-table-check --skip-official-candidates-check` → **2.0.0-beta.24**，完整版 25,349,041 B / Lite 25,162,287 B，两版离线包已出（组件版本表未更新，发版前需先更表再重打离线包） |
| 提交 | 依赖 `03aeef77` + 自更新 `7acd3d94` + 组件更新 `c67a7528` + 乳摇 `46415a2c` + 收尾 `4994d582` + 结构树 `e9fd1008` + 表 `32d3029e`，以及四个 merge 提交 |

**官方文件本地副本收口（2026-12-12，用户要求）**：口径是「官方基线备份完全不在本地备份，需要还原时直接走网络拉取」。核查了基线域、净化域、组件更新与乳摇/Poser 的备份点，结论与改动：

- **已经是网络取回**（不用改）：`baseline.restore_module` / `download_official_file` 一律按官方 CDN 下载到临时文件 → sha256 校验 → 原子替换；`sbm.remove` 缺原版时走官方 CDN；`poser` 部署 loader 时不再复制 `.bak`（2026-12-11 定案）。
- **两处残留已清掉**：① `<数据根>/game_original/files/`（旧离线副本 + `manifest.json`）以前只在「注入守卫」链路里清理，现在**启动自检就顺手清**（`selfcheck` 新增 `game_backup_residue` 一项，删了什么如实写进报告，无残留时不写噪音）；② 替换游戏目录 `nvngx_dlss.dll` 时**不再锁存** `*.game_original`（回滚一律走官方基线联网取回）。
- **不是官方副本、保持不动**：ReShade / DLSS5 / 组件升级的 `*.bak-<时间戳>`（组件可回滚）、净化备份区（用户文件的备份，可还原）、随包 `assets/` 里的载荷与两个 loader proxy（发布物 + 基线识别的历史样本）。
- 测试：新增 4 条（清副本 / 自检如实报告 / 无残留时静默 / 替换不留原版）；`tests/game` 121、`tests/architecture` 368、`tests/components` 171 全绿。

### 触摸形变 / `efmi_jiggle.py`（#40，2026-12-12 第二轮）

| 判据 | 证据 |
| --- | --- |
| ① 分层单向 | 新增 `usecases/library/touch_mod.py`（287 行）只经 `usecases/library/ports.py` 的文件端口动手；用例层不 import 适配器与门面；接口层不反向调；`test_library_module_layout` 与 `test_selfcheck_module_layout` 同步更新并通过 |
| ② 编排唯一 | 「库→归一→收编」的顺序只写在 `touch_mod.ensure_in_library` 一处；`bootstrap` / `api.prepare` / 自检三处都只调它，没有第二份顺序；启动顺序契约测试改成断言新函数名（仍排在 stage 之前） |
| ③ 领域不摸 OS | 新模块零 `os/subprocess/winreg/urllib/shutil`，无裸 `open()/read_text()`（目录搬运走新增的 `copy_tree` / `remove_tree` 端口） |
| ④ 端口由领域声明 | 库域端口新增两个目录原语，实现落 `mods/files.py`，`core._ports()` 注入；端口完整性守护绿 |
| ⑤ 边界有测试 | 新增 `tests/library/test_touch_mod.py` 12 条；`test_jiggle_efmi.py` 由 27 条改写为 10 条（删掉下载/进库/校验/节流/optout 的用例）；反向验证 2 条（去掉归一幂等短路、往归一里插一行联网调用，各变红一次并还原） |
| 删掉的能力 | 上游 Release 查询与纯 Mod 包挑选、下载/校验/解压、载荷与原始包落盘、哈希基线与损坏重铺、自动装进库、6 小时重试节流、optout 记账、接口层 `jiggle_update`、预检三条只为它服务的判据文案、组件更新与一键更新里的那一项、离线依赖包里的下载段与许可条目、组件版本表一行、前端「更新到最新版」按钮与文案 |
| 三个入口的新行为 | ① 一键启动/生成控制器：库里已有就只补 sidecar（不改勾选）、并清掉旧版还铺在 `EFMI\Mods` 顶层的那份；库里没有但有本地旧载荷/旧目录就**无网络**就地收编；都没有就什么都不做。之后照旧走 staging —— 与普通辅助 Mod 完全同一条路。② 自检：只读识别，库里有报版本与勾选状态，没有就说「可选 Mod，去上游下载后拖进库即可识别」，`ok=True` 不 manual。③ 设置页：按钮改成「去上游下载」并注明本程序不再代为下载 |
| 前端与产物 | `gen_bridge_types` 已重跑（187 方法，`jiggle_update` 消失）；`build_frontend` 已重跑（`web/dist/index.html` 589 KB / `overlay.html` 130 KB）；`vitest` 317 passed、`vue-tsc` 通过 |
| 回归 | `architecture` 368 / `library` 196（+12）/ `components` 171 / `reshade-dlss` 321 / `launch` 269 / `config` 85 / `game` 121 全绿 |
| 结构树 | 删 `backend.game.jiggle-efmi`（5 段 source 全指向已删文件）；4 条入边改指 `backend.library.facade`；新增 `backend.library.usecases.touch-mod` 并补容器布局；`changes/` 与渲染数据里的旧 id 清掉；`validate` **0 error** / 警告 **227 条（与重构前持平）** |
| 保留项（主控拍板） | `jiggle_efmi_dir` 配置字段保留 —— 现在唯一用途是「找到老版本留在 `_payload` 的那份」做本地收编；`is_touch` 展示字段留在 `ModItem`（前端不再用它，删它要动后端 `to_dict`，不属本卡） |
| 提交 | 实现 `c51d41f4` + merge `2d840498` |
### 使用说明 / `README.md` + `docs/README.detailed.md` + `docs/FAQ.md`（#52）

| 判据 | 证据 |
| --- | --- |
| 读者口径 | 主 README 按**功能**列（换装 / 物理 / 摆姿 / 商城 / 面板 / 崩溃 / 环境），不按页面、不写机制；详细文档按页面（职责所在），FAQ 单开一份只答"要不要用、会遇到什么" |
| 事实对齐 | 面板 = 进程内外部分浮窗、默认 `Ctrl+Alt+F9`、两版都能用；服装 Mod 页已无「生成控制器」按钮；开关与设置分区用界面实文；完整版 = 轻量版 + ReShade 画质链 + DLSS5，第一人称在正文夹注（轻量版用 Poser 摆姿页） |
| 规模 | README 94 → 58（英 95 → 58）、详细 516 → 200（英 161 → 201，逐节同构）、FAQ 新增中英各 53 |
| 版本行 | 中英四份 + 发布说明标题由 `scripts/check_docs.py` 检查（构建时跑）：`1.7.5`，version.py = 2.0.0-beta.25（未发版停在最新正式 Release） |
| 检查 | 49 条相对链接与锚点全通；`check_docs.py` 通过（5 份文档 / 4 个 skill）；`tests/tools` 27、`tests/architecture` 368 全绿 |
| 连带改动 | 对外文字写法固化进 `emc-release-ops` §3（按功能、不写机制、≤60 行）、`emc-feature-dev` §2 加"给用户看的字不写实现"；skill 不许日期与历史，由 `check_docs.py` 拦 |
| 提交 | `df158056` `39cb8a71` `3b6c702c` `486bc3d1`（文档三稿）+ `7905fa1e`（skill 规则）+ `26ceebb7`（文档闸） |

### Mod 下载任务 / `moddl.py`（#45，2026-12-12 第二轮）

| 判据 | 证据 |
| --- | --- |
| ① 一文件一模块 | 接口层 `moddownload/` 8 个、用例层 `usecases/moddl/` 8 个，文件集合与分层表严格相等；最大 261 行，门面 119 行（≤200） |
| ② 编排唯一 | 「定落点 → 下载 → 按内容补后缀 → 失败清理」只写在 `usecases/moddl/download.py`；批次推进仍在既有队列状态机，用例层只出计数口径 |
| ③ 领域不摸 OS | 用例层零 `os/subprocess/winreg/urllib`、无裸 `open()`；落盘、嗅探、侧车、香蕉网取数全在接口层 |
| ④ 端口由领域声明 | 七个端口（文件 / 下载 / 嗅探 / 侧车 / HTTP / 香蕉网 / 观测）由用例层声明，适配器 103 行零判断薄转发，门面八个编排入口都注入 `build_ports()` |
| ⑤ 边界有测试 | 新增结构守护 13 条 + 行为用例 16 条；反向验证 3 条（用例层塞 `import os`、接口层反向 import 用例层、删一个端口方法，各变红一次并还原） |
| 门面保名 | 20 个旧公开名（含 `download` / `parse_urls` / `file_name_from` / `sniff_suffix` / `ensure_known_suffix` / `is_extractable` / `looks_like_slow` / `summarize` / `write_download_info` / 香蕉网四个入口 / `DOWNLOAD_INFO_NAME` / `EXTRACTABLE_SUFFIXES` / `GAMEBANA_ROOT_CATEGORIES` / `MOD_DOWNLOAD_STALL_SECONDS`）全部按旧名导出；下载页队列与商城详情零改动 |
| 回归 | `architecture` 381 / `downloads` 173 / `store` 93 / `launch` 269 全绿；本卡分支自测 `--changed` 1567 passed |
| 结构树 | 原先树里**没有**它（只是散在组件域的描述里）；这轮新建 `backend.moddl` 域 21 个节点（接口层 / 用例层 / 适配器 / 门面 + 16 个叶子），`validate` **0 error**、警告 **227 条（与重构前持平）** |
| 需要知道的差异 | `_cleanup_partial` 保名但返回值从路径列表变成**文件名列表**（仓库内无调用方）；旧私有 `_plain_text` 随实现进了用例层，无调用方 |
| 提交 | 实现 `bb608a5d` + 本提交前的 merge 提交 |
