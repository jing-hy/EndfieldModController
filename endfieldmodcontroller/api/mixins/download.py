# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载队列（开始/暂停/继续/取消/清空）。"""
from __future__ import annotations


import base64
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from ... import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect


from .core import _manual_extract_hint

class DownloadMixin:
    """Mod 下载队列（开始/暂停/继续/取消/清空）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def start_mod_download(self, urls: Any) -> dict[str, Any]:
        """把下载任务加进队列：**多任务并行**，每个任务内部再走 fastnet 的并发分块。

        解压/入库复用 `_import_archive_file()`（拖入 zip 那条已验证的链路：zip-slip 校验、
        自动提层、重名加后缀、收编与角色识别），所以"下载进来"和"拖进来"结果一致。

        ⚠️ **允许反复调用（追加任务）**（2026-10-07 用户要求「下载可以后台进行，
        **可以追加任务**，看商城不用下一个就跳转一次」）：正在下载时再调它**不再被拒**，
        而是把新项接到同一个队列，由正在跑的那个 worker 接着取；同一队列里
        **同来源 URL 只留一个**（商城连点同一个 Mod 不该下两份），重复数按 `skipped` 如实回报。
        """
        links = moddl.parse_urls(urls if isinstance(urls, str) else list(urls or []))
        if not links:
            return {"ok": False,
                    "message": "没看到有效的网址 —— 要 http:// 或 https:// 开头的直链，一行一个"}
        with self._mod_dl_lock:
            current = list(self._mod_dl.get("items", []))
            known = {str(item.get("origin_url") or item.get("url") or "") for item in current}
            fresh_links = [link for link in links if link not in known]
            skipped = len(links) - len(fresh_links)
            if not fresh_links:
                return {"ok": True, "added": 0, "skipped": skipped, "queued": len(current),
                        "message": "这些已经在下载队列里了", "items": current}
            if not current:
                # 上一批已结束（或压根没有）⇒ 开一份新记录。
                self._mod_dl = {
                    "cancel": False, "pause": False,
                    "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "done": False,
                    "dir": str(moddl.downloads_dir(self.config)),
                    "items": [],
                }
            else:
                # 没重启就**不清**「本次已入库」（2026-11-28 用户：「下载页的本次已入库不应该
                # 下完就清零」）—— 旧逻辑在上一批 done 时重建 `_mod_dl`，把已入库的项整份丢掉，
                # 下载页的「本次已入库」会变成 0 / 卡片消失。只重置批次标志，items 保留。
                self._mod_dl["done"] = False
                self._mod_dl["cancel"] = False
                self._mod_dl["pause"] = False
                self._mod_dl["started_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self._mod_dl["dir"] = str(moddl.downloads_dir(self.config))
            new_items = [
                {"url": link, "origin_url": link,      # origin_url = 用户粘的那个（香蕉网常是页面地址）
                 "name": moddl.file_name_from(link), "status": "等待中",
                 "percent": 0, "received": 0, "size": 0, "message": "", "path": ""}
                for link in fresh_links
            ]
            # ⚠️ **必须拿到真队列的引用再 extend**（2026-10-07 实测踩到）：上面读 `current`
            # 时为了不把锁里的对象暴露给外面而做了 `list(...)` 浅拷贝 —— 顺手拿它 `extend`
            # 的话，新任务只进了一个局部拷贝，**真队列一项都没多**。表现极隐蔽：
            # 返回值说"已加入 2 个"，队列里却只有 1 个，而 worker 那边什么都没多出来。
            queue = self._mod_dl.setdefault("items", [])
            queue.extend(new_items)
            self._mod_dl["done"] = False
            # 追加即"我要下"⇒ 顺手清掉暂停/终止标志，与"重新开一批"的旧语义一致。
            # （不清的话，上一批点过暂停会把刚加的这些一起停住，界面上看着像"没加上"。）
            self._mod_dl["pause"] = False
            self._mod_dl["cancel"] = False
            self._mod_dl_pending.extend(new_items)
            start_worker = not self._mod_dl_running
            if start_worker:
                self._mod_dl_running = True
            items = list(queue)
        extra = f"（另有 {skipped} 个已在队列里，跳过）" if skipped else ""
        launcher._append_log(
            self.config,
            f"Mod 下载: 加入 {len(new_items)} 个任务{extra}，当前队列 {len(items)} 个 "
            f"→ {moddl.downloads_dir(self.config)}")
        if start_worker:
            threading.Thread(target=self._mod_download_worker, daemon=True).start()
        return {"ok": True, "added": len(new_items), "total": len(new_items),
                "skipped": skipped, "queued": len(items), "items": items}

    def _mod_download_worker(self) -> None:
        """下载工作线程：**循环从待办里取件**，所以新任务可以随时追加进来。

        并行下载、**解压入库串行**（同一把锁）—— 文件系统操作串行更稳，也避免两个包
        同时往库里写时"重名加后缀"的判断互相打架。

        ⚠️⚠️ **为什么不是"一次一批、跑完退出"**（2026-10-07 改）：用户要求
        「下载可以后台进行，**可以追加任务**」。改成循环取件之后仍然**任何时刻只有一个
        worker**（`_mod_dl_running` 守着）—— 这条不能破：2026-10-04 有过教训，
        两个 worker 并发改同一份 `_mod_dl` 会让进度乱跳、完成标志互相覆盖、
        "解压入库串行"的假设也一起失效。
        """
        from concurrent.futures import ThreadPoolExecutor

        dest_dir = moddl.downloads_dir(self.config)
        paused = stopped = False
        counts: dict[str, int] = {}
        try:
            while True:
                with self._mod_dl_lock:
                    batch = list(self._mod_dl_pending)
                    self._mod_dl_pending.clear()
                    if not batch:
                        # ⚠️ **"判定没活了"与"复位 worker 标记"必须在同一把锁里做完**：
                        # 否则有竞态 —— worker 刚判完"没活了"、还没把 `_mod_dl_running`
                        # 置 False 的那个瞬间，商城正好追加一批新任务（它会看到
                        # `running=True` 而**不起新线程**），那批任务就永远没人下。
                        self._mod_dl["done"] = True
                        self._mod_dl_running = False
                        paused = bool(self._mod_dl.get("pause"))
                        stopped = bool(self._mod_dl.get("cancel"))
                        counts = moddl.summarize(self._mod_dl.get("items", []))
                        break
                with ThreadPoolExecutor(max_workers=min(4, max(1, len(batch)))) as pool:
                    futures = [pool.submit(self._mod_download_one, item, dest_dir) for item in batch]
                    for future in futures:
                        future.result()          # 异常已在 _mod_download_one 内部吞掉
                # **封面图一律不留**（用户 2026-10-02：「入库或者中断图片也要删」）——
                # 放在这里统一做，是因为任务有成功/失败/待手动解压三条出路径，逐条加容易漏。
                self._cleanup_download_covers(batch)
        except Exception as exc:  # noqa: BLE001 —— worker 崩了也必须复位，否则后续追加全卡死
            launcher._append_log(self.config, f"Mod 下载: 工作线程异常（{exc}）")
            with self._mod_dl_lock:
                self._mod_dl_pending.clear()
                self._mod_dl["done"] = True
                self._mod_dl_running = False
            return
        if paused or stopped:
            # 用户主动停的（2026-10-04 修）：别写成"全部结束" —— 他会以为没停下。
            # 也别把"已经下完并入库的那几个"说成还在跑：如实写"本次入库 N 个，
            # 其余保留断点/已终止"（他实测报过「暂停显示已下载并入库 1 个」的困惑）。
            launcher._append_log(
                self.config,
                f"Mod 下载: 已{'暂停' if paused else '终止'}"
                f"（本次已完成入库 {counts['imported']} 个，"
                f"{'其余保留断点，点「继续」接着下' if paused else '半成品已清理'}）")
        else:
            launcher._append_log(
                self.config,
                f"Mod 下载: 全部结束（入库 {counts['imported']}，需手动解压 {counts['manual']}，"
                f"失败 {counts['failed']}）")

    @staticmethod
    def _cover_data_uri(path: Any) -> str:
        """把封面图读成 data URI（WebView2 里 `file://` 读不到本地图，只能内联）。

        封面文件**随后就会被收尾清掉**，所以必须在删之前把它转好并留在任务上
        （2026-10-02 踩过：先删文件、后按需转 data URI ⇒ 界面上的封面变空白）。
        """
        import base64 as _base64

        try:
            blob = Path(path).read_bytes()
        except OSError:
            return ""
        if not blob or len(blob) > 400_000:
            return ""
        return "data:image/jpeg;base64," + _base64.b64encode(blob).decode("ascii")

    def _cleanup_download_covers(self, items: list[dict[str, Any]]) -> None:
        """清掉这次下载留在临时目录里的**封面图**。

        用户 2026-10-02：「入库或者中断图片也要删」。封面只用于"下载时先看一眼"，入库时
        已经**拷了一份进 Mod 目录**（`cover.jpg`，Mod 卡片读它），所以临时目录那份不管任务
        是成功、失败还是待手动解压，都不该留着。
        ⚠️ 只删任务自己记下的那个文件路径，不扫目录、不碰别的任务的东西。
        """
        for item in items:
            cover = Path(item.get("cover") or "")
            # **先转成 data URI 再删**：删完文件界面上的封面会变空白（2026-10-02 踩到）
            if item.get("cover") and "cover_data" not in item:
                item["cover_data"] = self._cover_data_uri(cover)
            try:
                if cover.is_file():
                    cover.unlink()
                    item["cover_cleaned"] = True
            except OSError:
                pass

    def _write_source_sidecar(self, mod_dir: Path, item: dict[str, Any]) -> None:
        """把「从哪个页面来的 / 网站分类」写进 `mod.meta.json`（**只补来源类字段**）。

        为什么需要它：`mod.meta.json` 是**程序读的**那份 sidecar —— `core.load_sidecar()`
        读的就是它，而 `ModInfo.source` / `source_id` 一直留着字段却没人写（下载只写了给人看的
        `download-info.json`）。用户 2026-10-04 要求「把 mod 在香蕉网中的分类接入管理器的分类」，
        分类要能被扫描带出来，就得落在这一份里。

        ⚠️⚠️ **绝不碰 `kind` / `group` / `character` 这三个键**：
        `core.infer_kind_and_group()` 只要看到 `meta["kind"]` 有值就**整块跳过自动判据**
        （那句"用户显式指定过"）。在这里写 `kind` 等于把自动识别永久冻住 ——
        那正是"看着接了、其实把判据废了"的做法。这里只补来源类的只读信息。

        写失败不影响入库结果（与 `write_download_info` 同一口径）；**读不动就整体跳过**，
        绝不用空对象覆盖用户已经改过的 sidecar。
        """
        import json as _json

        try:
            directory = Path(str(mod_dir))
            if not directory.is_dir():
                return
            meta_path = directory / "mod.meta.json"
            payload: dict[str, Any] = {}
            if meta_path.is_file():
                try:
                    loaded = _json.loads(meta_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    # ⚠️ 文件在、但内容不是合法 JSON —— **绝不能覆盖**：那会把用户手工设过的
                    # 角色/类型整份清掉（比不写这条来源信息严重得多）。
                    launcher._append_log(
                        self.config,
                        "Mod 下载: mod.meta.json 读不动（不是合法 JSON），已跳过来源信息写入（没动它）")
                    return
                if isinstance(loaded, dict):
                    payload = loaded
            if item.get("mod_id"):
                payload.setdefault("id", str(item["mod_id"]))
            name = str(item.get("title") or item.get("name") or "")
            if name:
                payload.setdefault("name", name)
            if item.get("site_category"):
                payload["source"] = "gamebanana"
                payload["source_id"] = str(item.get("site_id") or "")
                payload["source_page"] = str(item.get("page") or "")
                payload["site_category"] = str(item["site_category"])
                payload["site_category_root"] = str(item.get("site_category_root") or "")
            meta_path.write_text(
                _json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:  # noqa: BLE001 —— 写不进去只是少一条元数据
            launcher._append_log(
                self.config, f"Mod 下载: 来源信息没写进 mod.meta.json（{exc}）")

    def _retire_same_source(self, dest_dir: Any, *, source_url: str, file_url: str) -> list[str]:
        """把库里**同一个来源**的旧版移出（进 `mod-trash`，可找回）。

        用户 2026-10-03：「**对于确认下载地址一致的，要在入库的时候移出旧的**」。
        场景：同一份 Mod 重下/换新版后，库里会新旧两份并存（他今天就得手动清）。

        **判据必须"确认一致"**：只认 `download-info.json` 里记的
        `来源网址` / `文件网址` **完全相等**（不猜名字、不比相似度）——
        名字相同但来源不同的两个包（例如作者重发）不该被误伤。
        只动 `library` 里、且**不是刚入库的这个目录**的那些。
        """
        import json as _json
        import shutil as _shutil

        new_dir = Path(str(dest_dir)).resolve() if dest_dir else None
        src = str(source_url or "").strip()
        fil = str(file_url or "").strip()
        if new_dir is None or not (src or fil):
            return []
        trash = self.config.runtime_path / "backups" / "mod-trash"
        retired: list[str] = []
        try:
            candidates = [d for d in self.config.library_path.iterdir() if d.is_dir()]
        except OSError:
            return []
        for folder in candidates:
            try:
                if folder.resolve() == new_dir:
                    continue
            except OSError:
                continue
            info = folder / "download-info.json"
            if not info.is_file():
                continue                      # 没记录来源 ⇒ **不猜**，绝不动它
            try:
                data = _json.loads(info.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            same = ((src and str(data.get("来源网址") or "").strip() == src)
                    or (fil and str(data.get("文件网址") or "").strip() == fil))
            if not same:
                continue
            try:
                trash.mkdir(parents=True, exist_ok=True)
                target = trash / folder.name
                # 重名就加时间戳，绝不覆盖 trash 里已有的东西
                if target.exists():
                    import time as _t

                    target = trash / f"{folder.name}.{_t.strftime('%Y%m%d-%H%M%S')}"
                _shutil.move(str(folder), str(target))
                retired.append(folder.name)
            except OSError as exc:
                launcher._append_log(self.config, f"Mod 下载: 旧版 {folder.name} 移出失败（{exc}）")
        return retired

    def _mod_download_one(self, item: dict[str, Any], dest_dir: Path) -> None:
        url = item["url"]
        item["status"] = "下载中"

        # ⚠️⚠️ **「用户停了吗」这个判据必须在最前面就能用**（2026-10-04 修，用户实测）。
        # 原来 `cancelled()` 定义在真正开始下载之前、也只在下载循环里被检查 ⇒ 用户在
        # **探测阶段**（「读取香蕉网信息」＝ `gamebanana_profile` 请求 + 下封面，各 25 秒超时）
        # 点「暂停」或「终止」**完全没用**，界面上一直停在"探测中"。他的原话：
        #   「mod下载过程中，**探测期间无法暂停**」「点了**终止也还是探测中**」
        # 现在：探测前 / 探测后 / 封面 / 每个配套文件都检查，并把 `cancel=` 传进那两个网络请求。
        def cancelled() -> bool:
            with self._mod_dl_lock:
                return bool(self._mod_dl.get("cancel") or self._mod_dl.get("pause"))

        def finish_cancelled() -> None:
            """被用户停下时统一收尾：状态写「已暂停 / 已终止」+ 说明（**这不是失败**）。"""
            with self._mod_dl_lock:
                stopping = bool(self._mod_dl.get("pause"))
            item["status"] = "已暂停" if stopping else "已终止"
            item["message"] = ("暂停中（点「继续」会从断点接着下）" if stopping
                               else "已终止（半成品已清掉）")

        if cancelled():
            finish_cancelled()
            return
        # ⚠️ **必须在函数开头初始化**（2026-10-03 踩到）：它只在下面的 GameBanana 分支里被赋值，
        # 而普通 URL 直接下载不走那条路 ⇒ 后面读它就成了 `UnboundLocalError`，
        # 整个下载线程静默挂掉、任务永远停在"下载中"（7 个测试一起红了）。
        aux_files: list[dict[str, Any]] = []

        # 速度：滑动窗口（最近 5 秒）算，别用"总字节/总耗时"——那会被开头那段探测拖低，
        # 也别用瞬时值——那会跳。用户 2026-10-02：「下载过程要有进度条显示速度」。
        speed_history: list[tuple[float, int]] = []

        def progress(done: int, total: int) -> None:
            now = time.monotonic()
            item["received"] = int(done)
            item["size"] = int(total or 0)
            item["percent"] = int(done * 100 / total) if total else 0
            item["last_tick"] = time.time()          # 卡死检测用（见 mod_download_progress）
            speed_history.append((now, int(done)))
            while len(speed_history) > 1 and now - speed_history[0][0] > 5:
                speed_history.pop(0)
            span_seconds = now - speed_history[0][0]
            if span_seconds >= 0.5:
                item["speed_bps"] = max(0, int(done - speed_history[0][1])) / span_seconds
        item["last_tick"] = time.time()

        # ── 香蕉网（GameBanana）链接：先把页面元数据换成**真实文件直链**，顺手带一张封面 ──
        # 用户 2026-10-02：「看看能不能看到网址是香蕉网…就拉取资源同时拉取一张图片，
        # 然后如果访问不上，就弹窗提示无法访问，建议检查 vpn」。
        banana_id = moddl.gamebanana_id(url)
        if banana_id is not None:
            from ... import fastnet as _fastnet

            item["status"] = "读取香蕉网信息"
            try:
                # 把 cancel 传进去 ⇒ 探测本身也能被「暂停 / 终止」打断（见上面 cancelled() 说明）
                profile = moddl.gamebanana_profile(banana_id, cancel=cancelled)
            except _fastnet.Cancelled:
                finish_cancelled()
                return
            except moddl.GameBananaUnreachable as exc:
                # 这里刻意**不**抛给上层：一个任务失败不该影响同一批里的其它任务
                item["status"] = "失败"
                item["unreachable"] = True
                detail = str(exc)[:120]
                item["message"] = ("访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                                   "建议检查 VPN 或加速器后重试。" + (f"（{detail}）" if detail else ""))
                launcher._append_log(self.config, f"Mod 下载: 香蕉网 {banana_id} 访问失败：{exc}")
                return
            # 探测拿到结果后**立刻再查一次**：用户可能就是在探测期间点的暂停/终止
            if cancelled():
                finish_cancelled()
                return
            files = profile["files"]
            # ⚠️⚠️ **按更新时间挑主包，并把配套小文件一起下**（2026-10-03 用户实测：
            #     「uimod 好像没生效」）。
            # 原先这里是 `next((entry for entry in files if not archived), files[0])`
            # —— 取"列表第一个未归档的"，而 API 的 `_aFiles` **不是按时间排的**：
            # 那个 Mod 的顺序是 1.3.1(86MB) / _core_2 / _core_ffd68 / 1.8.2(957MB)，
            # 于是下载到了 **1.3.1 旧版**；而真正的 `_Core.ini`（作者单独发的
            # `_core_2.zip`，275 B）**从来没被下载过** —— 主包缺它根本不工作。
            # ⚠️⚠️ **先看"最新版需要下什么"，再决定下哪些**（用户 2026-10-04 要求：
            # 「应该先去 gamebanana.com/mods/updates/<id>，看**最新版需要下什么资源**，
            # 然后再去下载，而不是一上来就下最新的包」）。
            # `required_ids` = 最新那条更新记录的 `_aFileRowIds`（实测 mod 690864 的 1.8.2
            # 给出 [1813631, 1809855] ⇒ `changescreens_182.zip` + `_core_2.zip`）。
            # 没有更新记录（老 Mod / 接口取不到）时才退回"按时间挑最新主包"。
            picked, aux_files = moddl.split_mod_files(files, profile.get("required_ids"))
            if picked is None:
                item["status"] = "失败"
                item["message"] = "这个页面里没有可下载的文件"
                return
            item["title"] = profile["name"]
            item["author"] = profile["author"]
            item["game"] = profile["game"]
            item["page"] = profile.get("page", "")
            # 网站分类（`Skins` / `UI` / `Other/Misc`，Skins 下还带角色名）——
            # 用户 2026-10-04：「把 mod 在香蕉网中的分类接入管理器的分类」。
            # ProfilePage 本来就带这两个字段，所以**这一项不产生任何额外请求**；
            # 先挂在任务项上，入库时写进这个 Mod 自己的 sidecar（见下面 write_download_info）。
            category = profile.get("category") or {}
            if category.get("path"):
                item["site_category"] = str(category["path"])
                item["site_category_root"] = str(category.get("root") or "")
                item["site_id"] = str(banana_id)
            item["version"] = picked.get("version") or profile.get("version") or ""
            item["url"] = picked["url"]              # ← 换成真实下载直链
            item["name"] = picked.get("file") or item.get("name") or ""
            notes = [f"香蕉网：{profile['name']}"]
            if profile["author"]:
                notes.append(f"作者 {profile['author']}")
            if item["version"]:
                notes.append(str(item["version"]))
            latest = profile.get("latest_update") or {}
            if latest:
                # 「按最新更新的资源清单下载」——这是用户 2026-10-04 要的口径。
                label = f"最新更新 v{latest['version']}" if latest.get("version") else "最新更新"
                notes.append(f"按{label}的资源清单下载 {1 + len(aux_files)} 个文件")
                if latest.get("text"):
                    notes.append(f"更新说明：{str(latest['text'])[:120]}")
                if profile.get("required_missing"):
                    notes.append(f"（清单里有 {len(profile['required_missing'])} 个文件已被作者删除，已跳过）")
            elif len(files) > 1:
                notes.append(f"共 {len(files)} 个文件，这个页面没有更新记录，按更新时间取最新主包")
            if aux_files:
                notes.append(f"另有 {len(aux_files)} 个配套文件会一并下载")
            item["note"] = " · ".join(notes)
            if profile["game"] and "endfield" not in profile["game"].lower():
                item["message"] = f"⚠ 这个 Mod 属于「{profile['game']}」，不是终末地的"
            if profile["cover"]:
                # 封面同样是网络请求（25 秒）—— 也要能被打断
                cover = moddl.download_cover(profile["cover"], dest_dir, cancel=cancelled)
                if cover is not None:
                    item["cover"] = str(cover)
            if cancelled():
                finish_cancelled()
                return
            item["status"] = "下载中"
            url = item["url"]

        path, error, slow = moddl.download(
            url, dest_dir, progress=progress, name=item.get("name") or "",
            cancel=cancelled,
            # 暂停要留断点（下次能续），终止不留。
            # ⚠️ **必须传函数、不能传值**（2026-10-06 修）：传值 = 在"进入下载"那一刻就
            # 定死了，而用户是在下载**跑起来之后**才点暂停/终止的 ⇒ 点暂停也会被当成终止
            # （半成品被清、弹窗报「已终止」）。详见 `moddl.download` 里那段说明。
            keep_partial=lambda: bool(self._mod_dl.get("pause")),
            log=lambda message: launcher._append_log(self.config, message))
        # ⚠️ **配套小文件一并下载**（2026-10-03）：作者单独发的 `_Core.ini` 这类文件
        # 主包缺它根本不工作（实测那个 UI Mod 就是），而它一直没被下载过。
        # 失败**不算主包失败**（主包已经下好了），只记一条日志。
        if path is not None and aux_files:
            for extra in aux_files:
                if cancelled():
                    break
                try:
                    launcher._append_log(
                        self.config, f"Mod 下载: 配套文件 {extra.get('file')}（{extra.get('size')} B）")
                    moddl.download(
                        extra["url"], dest_dir, name=extra.get("file") or "",
                        cancel=cancelled,
                        log=lambda message: launcher._append_log(self.config, message))
                except Exception as exc:  # noqa: BLE001 —— 配套失败不影响主包
                    launcher._append_log(
                        self.config, f"Mod 下载: 配套文件 {extra.get('file')} 失败（已忽略）：{exc}")
        if path is None:
            # 「已暂停」/「已终止」不是失败，如实标出来（用户点的，别报成错误）
            if error in ("已暂停", "已终止"):
                item["status"] = error
                item["message"] = "暂停中（点「继续」会从断点接着下）" if error == "已暂停" else "已终止"
                return
            item["status"] = "失败"
            item["message"] = error or "下载失败"
            # 「慢到被 fastnet 放弃」≠「文件坏了」：前者要提示开 VPN（用户 2026-10-02：
            # 「这么低速明显是没开 vpn，应该弹窗建议开 vpn 而不是纯失败」）
            if slow:
                item["slow"] = True
            return

        item["name"] = path.name
        item["path"] = str(path)
        item["percent"] = 100
        if not moddl.is_extractable(path.name):
            # **不去猜**：非 zip/7z/rar 一律留在临时目录，让用户自己解压（用户 2026-10-02 选的方案）
            #
            # ⚠️ **必须给出"文件在哪、要放到哪"**（2026-10-03 用户：「**下载或拖入解压失败
            # 或不支持没有弹出目标库和文件原位置，让用户手动解压**」—— 这正是那条 issue）。
            # 只写"请手动解压后把文件夹拖进 Mod 库"是不够的：用户不知道**那个文件在哪**、
            # 也**不知道该放到哪个目录**。这里把两个路径都带上，并用同一个 helper 生成
            # 可照做的指引（含一条能直接复制的 tar 命令）。
            item["status"] = "需手动解压"
            item["source_path"] = str(path)
            item["target_dir"] = str(self.config.library_path)
            # 注意措辞：状态叫「需手动解压」，消息里也要出现这四个字（测试与用户搜索都依赖它）
            item["message"] = _manual_extract_hint(
                "需手动解压：这个格式不能自动解压（只支持 "
                + " / ".join(moddl.EXTRACTABLE_SUFFIXES) + "）",
                path, self.config.library_path)
            return

        item["status"] = "解压中"
        try:
            with self._mod_dl_lock:      # 解压 + 入库串行
                result = self._import_archive_file(path, path.name)
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "message": f"解压失败：{exc}"}

        if result.get("ok"):
            item["status"] = "已入库"
            item["mod_id"] = result.get("mod_id", "")
            item["group"] = result.get("group", "")
            item["need_confirm"] = bool(result.get("need_confirm"))
            # 「解压进了库目录」和「Mod 库里多了一个 Mod」不是一回事：没有 .ini 的包
            # 不会成为 Mod 条目（`core.scan_library` 直接跳过），界面上只写一句绿色
            # 「已入库」会让人以为装好了、然后在服装页怎么都找不到（2026-11-29 现场：
            # 香蕉网「基石配色-管理员」只带一个 .bem 模型文件，没有任何 .ini）。
            # 这里把 warning 单独挂出来，前端据此把徽章换成黄色并说清原因。
            item["warning"] = str(result.get("warning") or "")
            item["message"] = result.get("warning") or result.get("name") or "已解压进 Mod 库"
            # **入库成功后删掉下载目录里的源包**（用户 2026-10-02：「成功入库就删掉」）——
            # 内容已经在 Mod 库里了，留着只是占空间。只删这一次下回来的那个文件（`path` 是
            # download() 返回的、可能已被按内容补过后缀的那个），**绝不碰下载目录里别的东西**；
            # 删不掉也只是留个文件，不影响任务结果。
            try:
                if path.exists():
                    path.unlink()
                    item["source_removed"] = True
                    launcher._append_log(self.config, f"Mod 下载: 已入库，已清理源包 {path.name}")
            except OSError as exc:
                launcher._append_log(self.config, f"Mod 下载: 源包没删掉（{exc}），留着不影响使用")
            # 在这个 Mod **自己的文件夹**里留一份"从哪下的、什么时候下的"
            # （用户 2026-10-02：「还有每个 mod 文件夹内都要保存下载地址、时间这些信息」）
            dest_dir = result.get("dest") or ""
            if dest_dir:
                written = moddl.write_download_info(
                    Path(dest_dir),
                    source_url=item.get("origin_url") or item.get("url") or "",
                    file_url=item.get("url") or "",
                    file_name=item.get("name") or "",
                    title=item.get("title") or "",
                    author=item.get("author") or "",
                    version=item.get("version") or "",
                    game=item.get("game") or "",
                    page=item.get("page") or "",
                    site="GameBanana" if item.get("title") else "",
                    site_category=item.get("site_category") or "",
                )
                if written is not None:
                    item["info_file"] = str(written)
                    launcher._append_log(self.config, f"Mod 下载: 已写入下载信息 {written.name}")
                # 把「从哪个页面来的 / 网站分类」写进**程序读的**那份 sidecar（`mod.meta.json`），
                # 这样扫描时就能带出来（`core.ModInfo.source` / `source_id` / `site_category`）。
                self._write_source_sidecar(Path(dest_dir), item)
                # ⚠️ **同来源的旧版自动移出**（2026-10-03 用户：
                #     「对于确认下载地址一致的，要在入库的时候移出旧的」）。
                # 场景：同一份 Mod 修好后重新下载（或换了新版），库里会同时躺着新旧两份 ——
                # 用户得手动去清，忘了就两个版本混着（他今天正是这样）。
                # 判据 = `download-info.json` 里的**来源网址/文件网址完全一致**（这是"确认一致"），
                # 动作 = 移进 `mod-trash`（**可找回**，不是删除），并如实记日志。
                retired = self._retire_same_source(
                    dest_dir,
                    source_url=item.get("origin_url") or item.get("url") or "",
                    file_url=item.get("url") or "",
                )
                if retired:
                    item["retired"] = retired
                    launcher._append_log(
                        self.config,
                        f"Mod 下载: 同来源的旧版已移出 —— {'、'.join(retired)}（在 runtime\\backups\\mod-trash 可找回）")
                # **把香蕉网的封面存成 Mod 目录里的 `cover.<ext>`** —— 这样 Mod 库卡片就有图了
                # （用户 2026-10-02：「mod库也读不出图片」）。刻意**复用现成通道**而不是另造：
                # `core.find_cover()` 的 COVER_HINTS 里就有 "cover"，命中后前端 `loadCovers()`
                # 会通过 `api.get_mod_cover` 把它读出来。
                cover_source = Path(item.get("cover") or "")
                if cover_source.is_file():
                    try:
                        suffix = cover_source.suffix.lower() or ".jpg"
                        shutil.copyfile(cover_source, Path(dest_dir) / f"cover{suffix}")
                        item["cover_saved"] = True
                    except OSError as exc:
                        launcher._append_log(self.config, f"Mod 下载: 封面没存进库（{exc}）")
                # ⚠️ 2026-11-29 修（用户：「有图片，不重启识别不到」）：上面这几步刚刚改过
                # 这个 Mod 目录（写了 mod.meta.json、拷了 cover.jpg、还可能移走了旧版），
                # 而 `_mods()` 的扫描结果在**解压那一刻**就缓存好了 —— 不失效的话，前端
                # 拿到的仍是"没有封面"的旧列表，必须重启管理器重新扫描才看得到图。
                # 只清缓存，下一次列表请求会重扫（这里不主动扫，避免下载线程里做重活）。
                self._invalidate_mods()
        else:
            # ⚠️ **下载侧的解压失败也要给出两个路径**（2026-10-03 用户：
            # 「issue 反馈的应该也是类似问题，**下载或拖入解压失败或不支持没有弹出
            # 目标库和文件原位置**，让用户手动解压」）。
            # `_import_archive_file` 现在会回 `source_path` / `target_dir`，
            # 这里**优先用它给的**（它拿到的 `path` 才是最终落盘的那个、可能已被按内容补过后缀）；
            # 万一没有（旧路径 / 异常兜底），就用本任务自己的 `path` 与 Mod 库补上。
            item["status"] = "需手动解压"
            item["source_path"] = str(result.get("source_path") or path)
            item["target_dir"] = str(result.get("target_dir") or self.config.library_path)
            item["message"] = result.get("message") or _manual_extract_hint(
                "解压失败，请手动处理", path, self.config.library_path)

    def mod_download_progress(self) -> dict[str, Any]:
        """给前端轮询：任务列表 + 计数（下载中/已入库/需手动解压/失败）。

        香蕉网任务的封面图在这里转成 **data URI** 一并给前端 —— WebView2 里 `file://`
        读本地图片会被拦，而缩略图只有几十 KB，直接内联最省事（只转一次，结果缓存在任务上）。
        """
        import base64

        with self._mod_dl_lock:
            items = [dict(item) for item in self._mod_dl.get("items", [])]
            done = bool(self._mod_dl.get("done", True))
            payload = dict(self._mod_dl)
        # 总进度（字节口径）—— 依赖页那个进度条在下载期间就显示它 + 速度
        # （用户 2026-10-02：「下载过程要有进度条显示速度，现在进度条不走，显示 0/0」）。
        # ⚠️ 体积未知的任务（服务器没给 Content-Length）不参与分母，否则百分比会乱跳。
        known_total = sum(int(item.get("size") or 0) for item in items)
        done_bytes = sum(int(item.get("received") or 0) for item in items)
        payload["done_bytes"] = done_bytes
        payload["total_bytes"] = known_total
        payload["speed_bps"] = sum(float(item.get("speed_bps") or 0) for item in items)
        # **「香蕉网高速下载」的状态**（2026-10-03 用户：「香蕉网高速下载逻辑也加进去」）。
        # 前端要能如实说清"现在是不是在并发加速、用了多少条连接"，否则"下载很慢"这件事
        # 用户没法判断是线路问题还是没开加速（他 2026-10-03 问的正是这个）。
        # 数据源：`fastnet` 每次下载都会把报告存进 `_STATE["last"]`（含 `threads` /
        # `boosted` / `reason` / `probe_mbps` / `mbps`）—— 任务字典里没有这些字段。
        try:
            from ... import fastnet as _fastnet
            with _fastnet._STATE_LOCK:
                last_report = dict(_fastnet._STATE.get("last") or {})
            payload["policy"] = _fastnet.get_policy()
        except Exception:  # noqa: BLE001
            last_report = {}
            payload["policy"] = ""
        payload["last_report"] = last_report
        payload["threads"] = int(last_report.get("threads") or 0)
        payload["accelerating"] = bool(last_report.get("boosted")) or payload["threads"] > 1
        # **卡死检测**：有任务长时间没有任何数据往来，就判它失败。
        # 用户 2026-10-02 实测遇到"卡片一直显示下载中、进度条 0/0、速度也没有"——
        # 那就是下载线程卡在探测/重试里了，界面必须如实收尾，不能永远挂着"进行中"。
        # 在这里做（前端每秒轮询必然经过）不需要额外线程；只改状态，不强行杀线程。
        now_wall = time.time()
        for item in items:
            if item.get("status") in ("下载中", "解压中") and \
                    now_wall - float(item.get("last_tick") or now_wall) > moddl.MOD_DOWNLOAD_STALL_SECONDS:
                item["status"] = "失败"
                item["message"] = (f"超过 {moddl.MOD_DOWNLOAD_STALL_SECONDS // 60} 分钟没有任何数据往来，"
                                   f"判定为卡死（线路断了 / 站点不通）—— 可重试，或开加速器后重试")
                item["stalled"] = True
                launcher._append_log(
                    self.config,
                    f"Mod 下载: {item.get('name') or item.get('url')} 卡死（长时间无数据），已判失败")
        for item in items:
            if item.get("cover") and "cover_data" not in item:
                item["cover_data"] = self._cover_data_uri(item["cover"])
        counts = moddl.summarize(items)
        return {
            "ok": True, "items": items, "done": done, "counts": counts,
            "dir": payload.get("dir", str(moddl.downloads_dir(self.config))),
            "started_at": payload.get("started_at", ""),
            # ⚠️ 这几个**必须一起返回**（2026-10-03）：上面虽然写进了 `payload`，
            # 但这里 return 的是**重新构造的字典**、没有带上 payload ⇒ 前端永远拿到空值。
            # 它们是「香蕉网高速下载」的状态显示依据（几连接 / 是否在加速 / 当前策略）。
            "done_bytes": payload.get("done_bytes", 0),
            "total_bytes": payload.get("total_bytes", 0),
            "speed_bps": payload.get("speed_bps", 0),
            "policy": payload.get("policy", ""),
            "threads": payload.get("threads", 0),
            "accelerating": payload.get("accelerating", False),
            "last_report": payload.get("last_report", {}),
        }

    def active_download_count(self) -> int:
        """还有几个下载任务在跑（关窗口的原生确认框要显示这个数字）。"""
        with self._mod_dl_lock:
            return len(downloads.active_items(self._mod_dl.get("items", [])))

    def has_active_downloads(self) -> bool:
        """有没有正在跑的下载任务 —— 关窗口前要问一句（用户 2026-10-02 要求）。"""
        return self.active_download_count() > 0

    def cancel_mod_downloads(self) -> dict[str, Any]:
        """**终止**全部下载（用户 2026-10-02：「下载需要终止和暂停按钮」）。

        置标志位，下载线程会在下一个数据块边界停下来（`fastnet.Cancelled`），
        半成品由 `moddl` 清掉 —— 终止就是干干净净地停。
        """
        with self._mod_dl_lock:
            self._mod_dl["cancel"] = True
            self._mod_dl["pause"] = False
        launcher._append_log(self.config, "Mod 下载: 用户点了终止")
        return {"ok": True}

    def pause_mod_downloads(self) -> dict[str, Any]:
        """**暂停**全部下载：停下但**保留断点**，下次「继续」能接着下（fastnet 支持续传）。"""
        with self._mod_dl_lock:
            self._mod_dl["pause"] = True
            self._mod_dl["cancel"] = False
        launcher._append_log(self.config, "Mod 下载: 用户点了暂停（保留断点）")
        return {"ok": True}

    def resume_mod_downloads(self) -> dict[str, Any]:
        """**继续**：清掉暂停标志，把停下的任务放回待办队列（断点续传会跳过已下的部分）。

        ⚠️ 2026-10-07 起不再"自己另起一个 worker 线程"：与 `start_mod_download` 共用
        **同一套追加机制**（放回 `_mod_dl_pending` + 按 `_mod_dl_running` 决定要不要起线程）。
        以前两条路各写一份"重新起线程"的判断，正是 2026-10-04 那次"两个 worker 并发改
        `_mod_dl`"的温床 —— 现在只有一处判定（`_mod_dl_running`），漏判不可能发生。
        """
        with self._mod_dl_lock:
            self._mod_dl["pause"] = False
            self._mod_dl["cancel"] = False
            pending = [item for item in self._mod_dl.get("items", [])
                       if item.get("status") in ("已暂停", "已终止")]
            if not pending:
                return {"ok": True, "resumed": 0}
            for item in pending:
                item["status"] = "等待中"
                item["message"] = ""
            # `done` 必须翻回 False：`mod_download_progress` 靠它告诉界面"还在跑"，
            # 而 worker 结束时刚把它设成 True（不清的话界面立刻显示"已完成"）。
            self._mod_dl["done"] = False
            self._mod_dl_pending.extend(pending)
            start_worker = not self._mod_dl_running
            if start_worker:
                self._mod_dl_running = True
        launcher._append_log(self.config, f"Mod 下载: 继续 {len(pending)} 个任务（断点续传）")
        if start_worker:
            threading.Thread(target=self._mod_download_worker, daemon=True).start()
        return {"ok": True, "resumed": len(pending)}

    def clear_mod_downloads(self) -> dict[str, Any]:
        """清掉下载任务记录（界面上的「清除记录」按钮）。

        用户 2026-10-02：「这个卡片要去掉」—— 残留的任务行（尤其卡死的那些）得能让用户
        自己扫掉。**有任务正在跑时拒绝**：清记录不能把正在下的东西也抹掉。
        """
        with self._mod_dl_lock:
            active = downloads.active_items(self._mod_dl.get("items", []))
            if active:
                return {"ok": False, "message": f"还有 {len(active)} 个任务在跑，等它们结束再清"}
            self._mod_dl = {"items": [], "done": True, "started_at": "", "dir": ""}
            # ⚠️ **待办也要一起清**（2026-10-07 加）：worker 循环取件之后，"清记录"和
            # "待办队列"是两份状态；只清前者的话，队列里剩下的旧项会把刚清空的记录
            # 重新拉起来（用户看到的是"清了又自己冒出来"）。
            self._mod_dl_pending.clear()
        launcher._append_log(self.config, "Mod 下载: 已清除任务记录")
        return {"ok": True}

    # ── 下载中心（用户 2026-10-07：「把下载从依赖里面抽出来，之前是所有下载跳转依赖的
    #    现在都跳转下载，依赖也跳转下载，下载可以后台进行，可以追加任务」）──────────

    def downloads_snapshot(self) -> dict[str, Any]:
        """下载页要的全部状态：Mod 队列 + 依赖/组件任务，归一化成同一形状。

        侧栏「下载」徽标读这里的 `active`，页面读 `tasks` —— **只有这一份真源**，
        依赖页不再自己维护一份进度（那是用户明确要求瘦身掉的东西）。
        """
        with self._mod_dl_lock:
            items_ref = list(self._mod_dl.get("items", []))
            mod_dl = {key: value for key, value in self._mod_dl.items() if key != "items"}
        # 封面转 data URI 要在**锁外**做（读文件 + base64），且写回**原对象**——
        # 与 `mod_download_progress` 同一套：转换一次就缓存在任务上，下次轮询不再读盘。
        for item in items_ref:
            if item.get("cover") and "cover_data" not in item:
                item["cover_data"] = self._cover_data_uri(item["cover"])
        mod_dl["items"] = items_ref
        counts = moddl.summarize(items_ref)
        with self._avatar_lock:
            avatar_task = dict(self._avatar_task) if self._avatar_task else None
        return downloads.snapshot(
            mod_dl=mod_dl,
            dep_task=self._dep_task,
            avatar_task=avatar_task,
            official_task=self._official_task,
            downloads_dir=str(moddl.downloads_dir(self.config)),
            mod_counts=counts,
        )

    def downloads_active_count(self) -> dict[str, Any]:
        """侧栏徽标用：只要数字与速度。

        刻意**不构造整份清单**（徽标每秒轮询，而清单里带着几十个任务项与封面 data URI）。
        """
        with self._mod_dl_lock:
            items = list(self._mod_dl.get("items", []))
        active = len(downloads.active_items(items))
        speed = sum(float(item.get("speed_bps") or 0.0) for item in items)
        dep = self._dep_task or {}
        if dep.get("running"):
            active += 1
            speed += float(dep.get("speed_bps") or 0.0)
        with self._avatar_lock:
            if (self._avatar_task or {}).get("running"):
                active += 1
        official = self._official_task or {}
        if official.get("running"):
            active += 1
            speed += float(official.get("speed_bps") or 0.0)
        return {"ok": True, "active": active, "speed_bps": speed}

    def downloads_pause(self, task_id: str = "") -> dict[str, Any]:
        """下载页的「暂停」。

        目前只有 Mod 队列支持暂停/继续（依赖/组件下载是 `ensure_all` 顺下来的一条流程，
        没有"停在中间"的语义）—— 所以这里对别的任务类型**如实拒绝**，而不是给个点了没反应的按钮。
        """
        if task_id and task_id != downloads.KIND_MODS:
            return {"ok": False, "message": "这一类下载暂时不支持暂停"}
        return self.pause_mod_downloads()

    def downloads_resume(self, task_id: str = "") -> dict[str, Any]:
        if task_id and task_id != downloads.KIND_MODS:
            return {"ok": False, "message": "这一类下载暂时不支持继续"}
        return self.resume_mod_downloads()

    def downloads_cancel(self, task_id: str = "") -> dict[str, Any]:
        if task_id and task_id != downloads.KIND_MODS:
            return {"ok": False, "message": "这一类下载暂时不支持终止"}
        return self.cancel_mod_downloads()

    def downloads_clear(self, task_id: str = "") -> dict[str, Any]:
        if task_id and task_id != downloads.KIND_MODS:
            return {"ok": False, "message": "只能清除 Mod 下载队列的记录"}
        return self.clear_mod_downloads()

    # ── Mod 商城（GameBanana / 香蕉网）────────────────────────────────────────
    # 用户 2026-10-07：「我希望加入 mod 商城功能，可以看看 jasm 是怎么做的，
    # 然后匹配现在 emc 的 ui 和接入下载功能」+「mod 批量扫描、一键更新」。
    #
    # 三条硬约束全部来自实测（细节见 `modstore` 模块头）：
    # ① 三个列表端点里**只有 Subfeed 能排序、且每页固定 15**；`Mod/Index` 能翻大页但
    #    **完全不能排序**（`_sSort` 一律 400）⇒ "按点赞/浏览排行"只能**本地排**，因此需要全量索引；
    # ② 索引有 707 条（15 页 × 50）—— **绝不能在 GUI 线程上拉**，统一交给后台任务；
    # ③ 这里只拿元数据与链接，文件永远实时从 `dl/<fileId>` 拉（下载走既有链路）。

    def open_download_dir(self) -> dict[str, Any]:
        """打开下载临时目录（"需手动解压"那条提示旁边的按钮用）。"""
        target = moddl.downloads_dir(self.config)
        try:
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "message": f"创建下载目录失败：{exc}"}
        return self.open_path(str(target))
