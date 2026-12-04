---
name: emc-publish-alert
description: 在 EndfieldModController 的 alerts.json 里新增公告/预警，或判定某条既有条目还会不会弹：按 level 填 id/title/body/until/版本区间，本地真跑 overview 证明会弹，只提交该文件并 push，再用 fetch_document 复核线上。仅在处理 D:\zmdmod\modecontroller、用户说「加一条公告」「发个预警」「上次那个紧急状态失效了没有」「公告推上去了吗」时使用。
---

# EMC 公告 / 预警（alerts.json）

对象：`D:\zmdmod\modecontroller`。公告是**数据不是代码**：改 `alerts.json` 并 push 即生效 —— **不要改 .py、不要 bump 版本号、不要发 Release**。

## level 决定待遇

| level | 行为 |
| --- | --- |
| `info` / `warning` | 首屏弹一次，看过记已读（`_state/alerts_seen.json`）；不锁启动 |
| `critical` | 每次点「一键启动」都弹（不记已读、无开关），停留 `hold_seconds`（默认 10，上限 120），三选一：还原配置 / 保持但不启动 / 仍然启动 |

## 字段（`endfieldmodcontroller/alerts.py` 的 `normalize` 是准绳）

| 字段 | 说明 |
| --- | --- |
| `id` | **必填且唯一**，它就是已读键；缺 id 的条目会被整条丢掉 |
| `level` | 默认 `info`；写错词（`warn` / `urgent`）会**静默降级成 info** |
| `title` / `body` / `url` | body 用 `\n` 换行，**纯文本**（不解析 markdown） |
| `title_en` / `body_en` | 可选英文版；留空回落中文 |
| `hold_seconds` | 覆盖 `default_hold_seconds`，clamp 0..120 |
| `until` | `YYYY-MM-DD`（次日 0 点过期）或 ISO；**格式写错 = 永不过期** |
| `min_version` / `max_version` | 版本区间，比 `version.py` 的号；`1.7.4 > 1.7.4-beta.2 > 1.7.3` |
| `edition` | `both`（默认）/ `full` / `lite`，由 `edition_applies` 判 |

文档级字段 `schema` / `default_hold_seconds` / `_readme` 改写时**一个都不能丢**。

## Steps

1. **先读**：`alerts.json` + `alerts.py` 的 `normalize` / `is_expired` / `version_applies` / `overview`。
2. **写条目**（先整份读进变量再写，显式 LF）：
   ```python
   import json
   from pathlib import Path
   p = Path(r"D:\zmdmod\modecontroller\alerts.json")
   doc = json.loads(p.read_text(encoding="utf-8"))
   items = doc.setdefault("alerts", [])
   items.append({"id": "...", "level": "warning", "title": "...", "until": "2026-12-31", "body": "..."})
   p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
   ```
   id 先 `grep` 现有条目，别复用（复用 = 被当已读直接不弹）。正文不要写 `**加粗**`：弹窗按纯文本渲染。
3. **本地真跑证明会弹**（脚本落盘再跑，别用一行 `python -c` 传中文）：
   ```python
   import json, sys, tempfile
   from pathlib import Path
   sys.stdout.reconfigure(encoding="utf-8", errors="replace")
   sys.path.insert(0, r"D:\zmdmod\modecontroller")
   from endfieldmodcontroller import alerts, version
   doc = json.loads(Path(r"D:\zmdmod\modecontroller\alerts.json").read_text(encoding="utf-8"))
   print("本地版本:", version.__version__)
   for it in alerts.normalize(doc):
       print(" ", it["id"], it["until"], alerts.is_expired(it["until"]), alerts.version_applies(it))
   class _Cfg: runtime_path = Path(tempfile.mkdtemp(prefix="emc-seen-"))
   ov = alerts.overview(_Cfg(), document=doc)
   print("会弹:", [a["id"] for a in ov["announcements"]], "拦启动:", [c["id"] for c in ov["critical"]])
   ```
   判据：新 id 出现在 announcements（或 critical），且各自那行是 `过期=False`、`适用本版=True`。
   用临时 `runtime_path` 模拟新用户；直接 `AppConfig()` 会读到本机已读记录。
4. **只提交这一个文件**：`git add alerts.json` → commit → `git diff --stat HEAD~1` 必须是 **1 file changed**（整份重写 = 换行被换成 CRLF，回滚重写）。
5. **推送**：`python scripts/push.py`（先快照、失败就不推）。⚠️ 它只管 `docs/structure`，**不提交你的 alerts.json**。
6. **线上复核**（不是看本地）：`alerts.fetch_document(timeout=25)` → 线上含新 id，再对线上文档跑一次 `overview` 仍会弹。
7. **汇报**：commit hash + 只改 1 个文件 + 本地逐条表 + 线上复核输出。

## 判定「既有条目还生效吗」

1. 对每条打印 `until` / `is_expired` / `version_applies`（脚本同上，doc 换成线上）。
2. 结论落到具体一环：**已过期** / **版本区间不适用** / **命中已读**（只影响 info/warning）。说不清哪一环就没判据。
3. **critical 没有旁路**：与普通公告走同一道 `is_expired` + `version_applies`；后端两处调用（启动首屏、`prelaunch_alerts`）都过闸。
4. 过期条目可以留着，到期自然不弹；用户要清再删。

## Pitfalls

1. `overview()` 返回空 ≠ 失效：announcements 会被已读记录过滤（`mark_seen` 只留最近 200 个）。
2. `until` 格式错 = 永不过期（`is_expired` 解析失败返回 False）—— 写成 `2026/12/31` 的 critical 会**每次启动都弹**。
3. level 拼错静默降级成 info（本该锁启动的预警变成普通公告，且无报错）。
4. 别为发公告改 `.py`：那要走测试 + 前端产物 + 结构树，是另一条流程（`emc-structure-closeout`）。
5. `git add` 写明确路径，别 `-A` 带进别人的本地改动。

## 验收

- JSON 合法、条目 +1、id 不重复；本地 overview 会弹（过期=False、适用本版=True）。
- `git diff --stat HEAD~1` = 1 file changed 且增量；推送后线上 `fetch_document` 含新 id 且仍会弹。
- 汇报四样齐全：commit hash、改动文件（1 个）、本地逐条表、线上复核输出。
