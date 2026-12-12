---
name: emc-release-ops
description: 给 EndfieldModController 做对外动作时用：推送分支、发公告/预警、写发布说明与 README、走发布链路、把重构线合回 main。先确认当前基线再决定推哪、能不能发；对外文字怎么写（简化、按功能、不写机制）也在这里。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 对外动作（推送 / 公告 / 发布）

## 0. 先确认基线

```bash
git branch --show-current && ls RELEASE_DISABLED
```

| 看到 | 含义 |
| --- | --- |
| 分支 `v2` | 重构期：改动只进 v2，`main` 冻结 |
| 有 `RELEASE_DISABLED` | 发版链路已停：`--release` 构建、备附件、上传附件三个入口直接退出 |

## 1. 推送（唯一出口）

```bash
python scripts/push.py --dry-run   # 预检：快照 + 同步结构树 + 目标分支
python scripts/push.py             # 默认推当前基线（v2 期即 v2）
```

- 业务文件**自己** `git add` + commit；push.py 只提交结构树与日志。
- 验收：远端 SHA == 本地 HEAD、工作区干净。对不上先查，别重推。
- tag 不推（脚本不支持）；回滚锚点用提交或分支。

## 2. 发布（默认禁止）

- 开闸 = 删仓库根 `RELEASE_DISABLED`；关闸 = 建回并在文件里写原因。**未经用户明确同意不发 Release**。
- 三条命令（顺序不能反）：`gh release create <tag> --draft --notes-file RELEASE_NOTES.md` → `python scripts/upload_release_assets.py --tag <tag>` → `gh release edit <tag> --draft=false`（beta 加 `--prerelease`，且**不加** `--latest`）。
- 版本号由 `build_release.py` 自动写 `<最新 Release+1>-beta.N`，不手改。无 beta 推 latest，beta 必须 `--prerelease`。
- 发布说明：两节编号（bug修复 / 功能调整与新增）、每条 ≤30 字，写法见下一节。动笔前 `git log <上个 tag>..HEAD --oneline` 盘全量。

## 3. 对外文字（README / 发布说明 / 公告 / PR / 回复）

只答两个问题：**要不要用它、能得到什么**。答不上的句子删掉。

- **按功能写，不按页面 / 模块 / 文件写**：「换装」「物理效果」「摆姿」是功能；「某页支持拖入和搜索」是页面。
- **不写机制**：数据根、`config.json`、注入库 / staging、sha256、进度显示在哪、勾选何时生效、文件放哪 —— 都不进对外文字。
- 一条一句、动词开头；不写背景铺垫、形容词、"优化了体验"这类空话。
- README 骨架（照 MaaEnd）：居中标题 + 一句话定位 + 徽章 + 语言切换 + 指路 →「能玩什么」按功能 5~7 条 → 开始使用 3 步 → 两个版本（差异一句、风险一句）→ 反馈 → 许可与免责。**整篇 ≤60 行**，其余全部外链。
- 版本行（中英四份 + 发布说明标题）与 skill 违禁词由 `scripts/check_docs.py` 拦，构建时自动跑。

## 4. 公告 / 预警（`alerts.json`）

- 公告是**数据不是代码**：只改 `alerts.json`，不动 `.py`、不升版本、不发 Release。
- `level`：`info`/`warning` 首屏一次并记已读；`critical` 每次启动都弹、可拦启动。
- 必填 `id`（唯一，即已读键）；`until` 用 `YYYY-MM-DD`（写错=永不过期）；`level` 拼错静默降级 info。
- 改完**本地真跑** `alerts.overview`（临时 `runtime_path`）证明会弹，再只提交这一个文件（`git diff --stat` 应为 1 file changed）。
- 推上去后**对线上文档**再跑一次 overview，确认线上会弹。

## 5. 合回 main（重构验收后）

```bash
git switch main && git merge --ff-only v2
python scripts/push.py --branch main
git branch -d v2 && git push origin --delete v2
```

收尾：`push.py` 默认分支改回 main、删 `RELEASE_DISABLED`、按规则升 1.7.6 发 beta 验证。

## 验收

推完贴三样：目标分支、远端 SHA、工作区是否干净。发版/公告各贴本文对应判据，不写"已完成"。
