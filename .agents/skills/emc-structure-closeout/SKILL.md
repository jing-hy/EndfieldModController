---
name: emc-structure-closeout
description: 改完 EndfieldModController 源码后的收尾：跑测试、重建前端产物、结构树（normify）四步与镜像同步、构建 exe 并放进 modtest、追加手测条目。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 改完之后的收尾

对象：`D:\zmdmod\modecontroller`。**改了源码就走完这几步**，漏一步用户就会拿到"产物新、源码旧"或相反的状态。

## 0. 先确认收尾对象

跑 `git status --short` 与 `git diff --stat`，第一行报出：**本次改动 = <文件列表>；影响面 = 前端 / 后端 / 配置 / 测试 / 无**（必须落在一个枚举值上）。
工作区干净但用户说"我改了东西" ⇒ 立刻回报矛盾（可能已提交 / 在另一检出 / 没保存），**不许对着空气走流程**。
改了产品默认值 ⇒ 先想到依赖旧默认值的 fixture 会红：在它们的 `AppConfig(...)` 构造里显式写出前提，**不是回去改逻辑**。

## 1. 测试

```bash
python scripts/run_tests.py --changed       # 日常（会按依赖图选相关用例）
python scripts/run_tests.py tests --serial  # 交付/发版前一次，必须 0 failed
```

修过的 bug 要有测试钉住 + **反向验证**（退回修复 ⇒ 测试变红）。

## 2. 前端产物（改了 `frontend/` 就必做）

```bash
python scripts/build_frontend.py            # 顺序：主界面 → 覆盖层（别裸跑 vite，overlay 会被清掉）
```
产物是 `web/dist/index.html` + `web/dist/overlay/overlay.html`；**程序加载的是产物**。
给出产物 `LastWriteTime` 与 `frontend/src` 最新 mtime 的对比，别只说"检查通过"。

## 3. 结构树（normify，改了后端就必做）

真实数据在 `~/.dsh/profiles/desktop/normify-modecontroller/`；`docs/structure/` 是镜像。

```bash
python scripts/normify_realign.py --apply      # ① 按 git diff 平移 source 行号（每个版本只跑一次，非幂等）
```
```
② normify_module_refresh(project="modecontroller", repoRoot="D:\zmdmod\modecontroller", all=true)
③ normify_validate(...)     # 必须 0 error（warning 可接受）
④ normify_build(...) → normify_render(...)
```
```bash
python scripts/sync_structure.py               # ⑤ 镜像回仓库 docs/structure/
```

- 新增模块：`normify_module_upsert`（`state=planned` + `fingerprint=pending`），落地后 `refresh(ids=[...], activate=true)`。
- `deps.label.en` ≤ 30 字符；往某层加子模块后更新该层 layout 的 `order` / `groups`。
- 改了文件的行数就要 realign；**不要连跑两次**（第二次会按完整 diff 再平移一遍）。

## 4. 构建并送进测试目录

```bash
python scripts/build_release.py --no-push       # 自动取测试版本号 <最新 Release+1>-beta.N
```

- 发版构建才加 `--release`（版本号必须是正式号）。
- 它只把 exe 同步进 `..\modtest\`（其余文件不动），并核对 sha256。
- 离线包要一起给就用 `python scripts/build_deps_bundle.py`（默认同步一份进 modtest）。

## 5. 手测条目

`TESTING.md` 末尾按编号追加（新编号接末尾，老编号不动）：

```
| 编号 | 操作 | 预期结果 |
| --- | --- | --- |
| 698 ★★★ | 启动页打开「X」开关 | 依赖页出现…；目录里出现… |
```

## 硬性验收（不满足即视为没做完）

1. **禁止用"（假设）""应该""理论上"代替执行**；每步贴命令与关键输出（测试给条数、`git diff --stat` 贴原文、`normify_*` 贴 id 与状态）。工具不可用写"没做成 + 原因"，**不许写成通过**。
2. 动工前跑 `git status` / `git diff --stat`；没改 `frontend/` 就声明"跳过重建"并附证据，改了就必须重建。
3. 修过的 bug 有测试钉住并做了反向验证；回复里写测试名与红/绿两次结果。
4. 产物新鲜度给数字（产物 mtime vs `frontend/src` 最新 mtime）。
5. 收尾报告逐条可点验：测试条数、exe 完整路径 + SHA256、modtest 目标目录、normify change id 与状态、TESTING.md 新编号。**不许用"已完成"代替清单**。

## 版本号与发版

- 平常构建**不要手改版本号**：`build_release.py` 自动写 `<最新 Release+1>-beta.<N>`（N 自增）。
- 测试构建的 `-beta.N` **不写进 README**；发版时 `version.py` 收成正式号 → `build_release.py --release` → README 三处一致 → `prepare_release.py`。
- **无 beta 的推 latest，有 beta 的推 pre-release**（2026-12-05 用户定）：正式版用 `gh release create vX.Y.Z`，测试版必须 `--prerelease`，且不要让非测试用户拿到。
- `RELEASE_NOTES.md` 只在准备发版时更新；**未经用户明确同意不发 Release**（推 main ≠ 发版）。
