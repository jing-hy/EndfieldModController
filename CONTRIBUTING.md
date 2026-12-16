<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 维护者指南 —— 提交前照这份清单走

本仓库是《明日方舟：终末地》Mod 管理器 **EndfieldModController** 的源码。
这份文档写给**维护者 / 贡献者**：动手前知道边界，提交前把该更新的产出一并更新。

> 使用者文档：[README.md](README.md) / [docs/README.detailed.md](docs/README.detailed.md)。
> 给 **AI 助手**的准则在 [AGENTS.md](AGENTS.md)；按任务分的操作步骤在 [.agents/skills/](.agents/skills/)。

---

## 一、改动边界（别越线）

1. **只改本仓库**：`endfieldmodcontroller/`、`frontend/`、`web/`、`scripts/`、`tests/`、文档。
2. **不动第三方本体**：XXMI / EFMI / ReShade / SecondaryMotion / Poser / OptiScaler —— 改了会被上游覆盖、静默失效；它们的问题去它们自己的仓库提。
3. **`library/` 只读**：不删、不移、不改名、不整理；唯一删除入口是用户在卡片菜单点「移出 Mod 库」。
4. **改游戏目录前先备份、且可一键还原**；游戏在跑时先查文件占用，别硬替换。
5. **判断实例在不在跑**用 `scripts/who_is_running.py`（窗口 / 进程 / 锁文件 PID / exe 占用四条证据）。不要只看进程名 —— 源码启动时进程是 `pythonw.exe`。

---

## 二、提交前必做（一条都不能省）

1. **测试**：日常跑 `scripts/run_tests.py --changed`；交付 / 发版前跑一次全量（串行）。
   交付前一条命令是 `python scripts/check_all.py`（改动相关测试 + 前端 check + 文档 + 语法），
   push / 合并 / 发版前用 `--full`（全量测试 + 前端 vitest）；可 `--install-hook` 装成 pre-push。CI 已停用，全部本机跑。修 bug 必须配回归测试并做反向验证（退回修复 ⇒ 测试变红）。
2. **版本号**：本地 = 最新 Release + 1；测试构建由 `build_release.py` 自动取 `-beta.N`，不要手写。中英四份文档的版本行与 `RELEASE_NOTES.md` 的标题只写已经发出去的号（未发版时停在最新 Release），由 `python scripts/check_docs.py` 检查（构建时也会跑）。发版构建必须 `--release` 且版本号是正式号。
3. **结构树**：改过后端源码就跑四步（刷新 fingerprint → validate 0 error → build → render），再 `scripts/sync_structure.py` 把镜像刷进 `docs/structure/`。只改文档 / 测试可跳过。
4. **开发日志**：要留「为什么这么改 / 踩过什么坑」时，手写进 `docs/dev/`。
5. **面向用户的改动**：写 `RELEASE_NOTES.md`（格式见下）；改完**直接告诉用户这次要亲手验证哪几条**——怎么操作、看到什么算过、大概几分钟；由用户当场测，**不再维护手测文档**（`TESTING.md` 已于 2026-12-12 删除）。公告（`alerts.json`）只发大事：版本更新、功能上新默认不发。
6. **离线依赖包**：发版前重打两个包（`scripts/build_deps_bundle.py --all-editions`）。表里的组件版本更新了却不重打包 = 包里是旧货；被发版闸拦就更新表，不许用 `--skip-version-table-check` 绕过。
7. **版本形态**：Universal / Lite 同一份源码、由构建参数决定；Lite 运行期不含 ReShade 链路，两版共用数据根、自更新各取各的附件。

### 测试规范（2026-12-06 定）

1. **一个对象一个目录**：`tests/<组>/`，组 = 被测对象在 §五 的那一行；跨对象的结构契约只放 `tests/architecture/`，前端放 `frontend/`，`scripts/` 的放 `tools/`。配套代码放 `tests/support/`（不收集）。
2. **断言行为与产物**：断言程序输出、生成的文件、后端调用、状态迁移、AST 结构。断言源码文本（`.py`/`.vue` 里的字符串、注释、函数签名）**只允许**在 `tests/architecture/`，且要写清是哪条结构契约。
3. **不许断言"字面"**：测试里复算实现、断言常量 == 常量、只 `assert x is not None`、把 mock 调用次数当结论、**mount 后逐字断言界面文案**（改个措辞就红）—— 都不算测试。先问"它失败能说明什么"；答不出就不写，别为覆盖率凑数量（一个对象 3~8 条）。
4. **隔离**：路径一律 `tmp_path`；不联网；不碰真实游戏目录与 `runtime`；本机现场（Player.log / WER / 注册表 / 已装驱动）必须打桩，否则全量偶发红。
5. **领域测试注入 fake 端口**（`tests/support/fakes.py`），不 monkeypatch 真实接口实现；守护测试放 `tests/architecture/`，只看 AST 与文件形态。
6. **反向验证**：新增守护、新修 bug 的回归测试，退回修复 / 注入违规必须变红一次。跑法：`run_tests.py --changed`（日常）、`--group <组>`（单组）、`tests --serial`（交付前全量，**自动带上前端用例**）。
7. **前端用例**：`frontend/tests/*.test.js`（vitest + jsdom）。测**调用了什么、状态怎么变**（`bridge.call` 的方法与参数、开关后 store 的字段），不逐字断言文案、不读源码。首次 `cd frontend && npm install`；`npm test` 单跑。

---

## 三、提交与发布

**提交**：业务文件自己 add / commit —— `push.py` 与 `build_release.py` 都不会替你 commit（忘了就会 Everything up-to-date 白跑）。用显式路径提交，别 `git add -A` 把别人的本地改动带进去；临时脚本放 `_tmp/`，做完删掉。

**推送**：只走 `scripts/push.py`（先做状态快照，快照失败就不推；顺带同步并提交结构树）。验收看远端 SHA == 本地 HEAD、工作区干净。推分支 ≠ 发版。

**发布**（必须由项目所有者明确授权），支持正式版与 beta 预发布两种形态：
- **正式版**：收成正式号（不带 `-beta`）→ `--release` 发版构建 → 三处版本号一致 → `prepare_release.py` 备附件 → 建 draft（不带 `--prerelease`）→ `upload_release_assets.py` 传附件 → 转正（设为 latest）。
- **beta 测试版**：日常构建（`2.0.0-beta.N`）→ `prepare_release.py` 备附件 → 建 draft（带 `--prerelease`）→ `upload_release_assets.py` 传附件 → 转正（保持 `--prerelease`、不设 latest）。

- 顺序不能反：draft 阶段按 tag 查会 404，核对附件要按 release id。
- 只传两个、且都不带版本号的附件（完整版 exe + assets-bundle）；带版本号的副本只本地留档。
- 无 beta → latest；带 beta → pre-release 且不设 latest（正式通道永远只拿正式包）。
- 发完核对附件 sha256 与 `prepare_release.py` 打印的一致，并确认没有遗留 draft（GitHub 把 draft 排在最前，看起来像旧版本比新版本还新）。

### 发布说明怎么写

两节：`bug修复` / `功能调整与新增`，编号列表；每条一句话、≤30 汉字；每节 1~6 条，多了先合并同类。

句式只有三种：`修复了 <现象>` / `新增了 <能力>` / `把 <A> 改为 <B>`。写法（按功能、不写机制、不写细枝末节）与动笔前怎么盘全量见 `emc-release-ops` §3；新段先发给用户过目，说太长就重写而不是只删几个字。

---

## 四、代码约定（都是踩出来的）

1. **开关要真的有用**：UI 每个开关与后端真实动作一一对应，并实测开 / 关 / 启动时重放三条路径。
2. **能自动做掉的别用提示交付**：安全可逆的就自动做（备份 + 可还原 + 只动确定目标）并记一条 `fixed`；只有要用户决策或程序做不到才提示。
3. **不许静默失败**：`except` 至少写日志；面向用户的失败给一句人话；前端 `catch` 要上报 + 弹窗。
4. **别在启动流程里偷偷下载**：关掉自动更新 + 本地已就位 ⇒ 零网络请求；显式点击才真的下载。
5. **多个插件共用引导文件时当成一个整体**：任何一方的卸载 / 还原先问还有别人在用吗，被停用也算在用。
6. **归因先找对照**：没有对照证据就别下结论；不确定就说清缺什么。
7. **子进程一律带 `CREATE_NO_WINDOW`**（全程不出现黑窗）；启动脚本走 pythonw / vbs。
8. **弹窗文案自解释**：写动作本身，不写确定 / 取消；破坏性动作默认聚焦安全项。
9. **临时脚本放 `_tmp/`**；提交用显式路径。

---

## 五、模块职责（改代码前先在这里定位）

| 模块 | 职责 |
| --- | --- |
| `config.py` | 配置读写（原子写 / 损坏隔离）、路径解析、内嵌组件探测（带缓存，分深浅两档） |
| `core.py` | Mod 库扫描、角色识别、ini 解析、控制器产物生成、`d3dx_user.ini` 读写 |
| `activation.py` | 选择解析（同角色互斥 / 依赖按需）、staging 生成与清理（库保护护栏在这里） |
| `launch/` | 一键启动：`sequence` 编排 → `importers` / `addons` / `reshade_runtime` / `dlss5_targets` / `efmi_*` / `xxmi_config` / `safe_mode` → `procs` / `spawn` / `fs` / `state` 原语；`launcher.py` 只是 re-export 门面 |
| `api/` | 前端接口层：`__init__.py` 组合 16 个 mixin（`api/mixins/`）；构造必须保持快，重活丢后台 |
| `initialize.py` | 初始化自检（重建配置必须保留所有段、shader / preset、运行库、Mod 冲突检测） |
| `runtime_assets.py` | 随包资产展开与基线（DLSS 运行库按显卡架构选变体的唯一落点） |
| `runtime_deps.py` / `dependencies.py` | 内置组件清单与安装、下载与解压（逐文件原子替换） |
| `dlss5_fetcher.py` / `reshade_integration.py` | DLSS5 组件、ReShade 集成与游戏目录注入审计 |
| `secondary_motion.py` / `sbm_data_sync.py` | 物理效果：状态、注入、模板实例化、角色参数后台拉取（只补缺失，绝不碰用户预设） |
| `poser.py` | 摆姿 / MMD：状态、下载、调它自己的向导、开关（重命名 dll）、只读读它的页面 |
| `game_clean.py` | 游戏目录净化 / 还原（备份式、内容级判定、越界拒绝） |
| `fastnet.py` / `github.py` / `fsutil.py` | 下载（并发 / 镜像 / 校验）、GitHub 查询缓存、哈希与原子写 |
| `diagnostics.py` / `crashwatch.py` | 日志、诊断包采集、崩溃监视与归因 |
| `deviceinfo.py` | 设备与显卡（只读注册表 + ctypes，不起子进程） |
| `filewatch.py` | 文件守护：曾经在 + 连续两次缺 + 同组还有别的 ⇒ 提示加杀软白名单 |
| `hot_reload.py` | 热重载：找游戏窗口并发按键 |
| `version.py` | 全项目唯一版本口径 |
| `frontend/src/` | Vue 源码；产物 `web/dist/index.html` 随 exe 打包，改了必须先 build |

---

## 六、自动生成的产物（不要手改）

| 路径 | 谁生成 | 说明 |
| --- | --- | --- |
| `docs/structure/` | `scripts/sync_structure.py`（`push.py` 自动调用） | 结构树镜像：`modules/` 是源，`tree.json` / `normify.html` 是产物 |
| `web/dist/index.html` | `frontend/` 构建 | 前端单文件产物；先构建再打包 exe |
| `dist/*.exe`、`assets-bundle.zip` | `build_release.py` / `prepare_release.py` | 发布产物，不进 git |
| `dist/deps-bundle*.zip` | `build_deps_bundle.py --all-editions` | 离线依赖包，不进 Release，只走 QQ 群；构建后自动放一份进 `modtest` |
