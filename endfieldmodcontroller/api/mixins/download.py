# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载队列（开始/暂停/继续/取消/清空）。

这一层只剩**适配**：洗参数 → 调 @BT@usecases/session/tasks.py@BT@ → 把结果映射回 js_api 形状。
"批次怎么重置 / 哪些链接算重复 / 算不算卡死 / 停下的状态怎么标 / 完成后清哪个缓存"
全部在任务调度用例层（那里的注释带着每条判据的真实报障出处）。
"""
from __future__ import annotations

import shutil
import threading
import time
from pathlib import Path
from typing import Any

from ... import downloads, launcher, moddl
from ...messages import msg
from ...usecases.session import tasks as uc_tasks

from . import download_prefetch as _prefetch
from .core import _manual_extract_hint


class DownloadMixin:
    """Mod 下载队列（开始/暂停/继续/取消/清空）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def start_mod_download(self, urls: Any) -> dict[str, Any]:
        """把下载任务加进队列：**多任务并行**，每个任务内部再走 fastnet 的并发分块。

        解压/入库复用 @BT@_import_archive_file()@BT@（拖入 zip 那条已验证的链路：zip-slip 校验、
        自动提层、重名加后缀、收编与角色识别），所以"下载进来"和"拖进来"结果一致。

        ⚠️ **允许反复调用（追加任务）**（2026-10-07 用户要求「下载可以后台进行，
        **可以追加任务**，看商城不用下一个就跳转一次」）：正在下载时再调它**不再被拒**，
        而是把新项接到同一个队列，由正在跑的那个 worker 接着取；同一队列里
        **同来源 URL 只留一个**，重复数按 @BT@skipped@BT@ 如实回报（判据见 @BT@uc_tasks.split_new_links@BT@）。
        """
        ports = self.session_ports
        links = moddl.parse_urls(urls if isinstance(urls, str) else list(urls or []))
        if not links:
            return {"ok": False,
                    "message": msg("download.no_valid_urls")}
        started_at = ports.clock.stamp()
        target_dir = str(moddl.downloads_dir(self.config))
        with self._mod_dl_lock:
            state = ports.state.get("mod_dl") or {}
            items_now = list(state.get("items") or [])
            fresh, skipped = uc_tasks.split_new_links(items_now, links)
            if not fresh:
                return uc_tasks.already_queued(items_now, skipped)
            state = uc_tasks.start_batch(state, started_at=started_at, downloads_dir=target_dir)
            new_items = [uc_tasks.queue_item(link, moddl.file_name_from(link)) for link in fresh]
            # ⚠️ **必须拿到真队列的引用再 extend**（2026-10-07 实测踩到）：上面读 @BT@items@BT@ 时
            # 为了不把锁里的对象暴露给外面而做了浅拷贝 —— 顺手拿它 @BT@extend@BT@ 的话，新任务只进了
            # 一个局部拷贝，**真队列一项都没多**。表现极隐蔽：返回值说"已加入 2 个"，队列里却只有 1 个。
            state.setdefault("items", []).extend(new_items)
            ports.state.set("mod_dl", state)
            ports.state.get("mod_dl_pending").extend(new_items)
            queued = list(state.get("items") or [])
            start_worker = not self._mod_dl_running
            if start_worker:
                self._mod_dl_running = True
        ports.observe.log(uc_tasks.queue_message(
            added=len(new_items), skipped=skipped, queued=len(queued), downloads_dir=target_dir))
        # 加入下载列表后立刻在后台预取香蕉网元信息与封面，不等轮到它下载时才查。
        _prefetch.spawn_prefetch_gamebanana(self, new_items, Path(target_dir))
        if start_worker:
            threading.Thread(target=self._mod_download_worker, daemon=True).start()
        return uc_tasks.add_result(added=len(new_items), skipped=skipped, items=queued)

    def _mod_download_worker(self) -> None:
        """下载工作线程：**逐个串行下载**，同时只保持一个下载任务在跑。

        香蕉网并发多个任务容易互相抢带宽并触发限流，也拖慢暂停响应；
        改成每次从待办里取 1 条执行（元信息与封面已由入队时的预取线程提前拉好），
        暂停/终止也能在当前任务间立刻生效。
        """
        ports = self.session_ports
        dest_dir = moddl.downloads_dir(self.config)
        paused = stopped = False
        counts: dict[str, int] = {}
        try:
            while True:
                with self._mod_dl_lock:
                    queue = ports.state.get("mod_dl_pending")
                    if not queue:
                        # ⚠️ **"判定没活了"与"复位 worker 标记"必须在同一把锁里做完**：
                        # 否则有竞态 —— worker 刚判完"没活了"、还没把 @BT@_mod_dl_running@BT@
                        # 置 False 的那个瞬间，商城正好追加一批新任务（它会看到
                        # @BT@running=True@BT@ 而**不起新线程**），那批任务就永远没人下。
                        state = ports.state.get("mod_dl") or {}
                        paused, stopped = uc_tasks.worker_finished(state)
                        ports.state.set("mod_dl", state)
                        self._mod_dl_running = False
                        counts = moddl.summarize(state.get("items") or [])
                        break
                    if uc_tasks.is_stopped(ports.state.get("mod_dl") or {}):
                        paused_flag = bool((ports.state.get("mod_dl") or {}).get("pause"))
                        status, message = uc_tasks.stop_labels(paused_flag)
                        remaining = list(queue)
                        queue.clear()
                        for pending_item in remaining:
                            pending_item["status"] = status
                            pending_item["message"] = message
                        state = ports.state.get("mod_dl") or {}
                        paused, stopped = uc_tasks.worker_finished(state)
                        ports.state.set("mod_dl", state)
                        self._mod_dl_running = False
                        counts = moddl.summarize(state.get("items") or [])
                        break
                    item = queue.pop(0)
                self._mod_download_one(item, dest_dir)
                # **封面图一律不留**（用户 2026-10-02：「入库或者中断图片也要删」）——
                # 放在这里统一做，是因为任务有成功/失败/待手动解压三条出路径，逐条加容易漏。
                self._cleanup_download_covers([item])
        except Exception as exc:  # noqa: BLE001 —— worker 崩了也必须复位，否则后续追加全卡死
            ports.observe.log(uc_tasks.worker_crashed(exc))
            with self._mod_dl_lock:
                ports.state.get("mod_dl_pending").clear()
                state = ports.state.get("mod_dl") or {}
                state["done"] = True
                ports.state.set("mod_dl", state)
                self._mod_dl_running = False
            return
        ports.observe.log(uc_tasks.worker_finished_message(
            paused=paused, stopped=stopped, counts=counts))

    @staticmethod
    def _cover_data_uri(path: Any) -> str:
        """把封面图读成 data URI（WebView2 里 @BT@file://@BT@ 读不到本地图，只能内联）。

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
        已经**拷了一份进 Mod 目录**（@BT@cover.jpg@BT@，Mod 卡片读它），所以临时目录那份不管任务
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
        """把「从哪个页面来的 / 网站分类」写进 @BT@mod.meta.json@BT@（**只补来源类字段**）。

        为什么需要它：@BT@mod.meta.json@BT@ 是**程序读的**那份 sidecar —— @BT@core.load_sidecar()@BT@
        读的就是它，而 @BT@ModInfo.source@BT@ / @BT@source_id@BT@ 一直留着字段却没人写。用户
        2026-10-04 要求「把 mod 在香蕉网中的分类接入管理器的分类」，分类要能被扫描带出来，
        就得落在这一份里。写什么/不写什么由 @BT@uc_tasks.source_sidecar_fields@BT@ 决定。

        写失败不影响入库结果（与 @BT@write_download_info@BT@ 同一口径）；**读不动就整体跳过**，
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
            defaults, overrides = uc_tasks.source_sidecar_fields(item)
            for key, value in defaults.items():
                payload.setdefault(key, value)
            payload.update(overrides)
            meta_path.write_text(
                _json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:  # noqa: BLE001 —— 写不进去只是少一条元数据
            launcher._append_log(
                self.config, f"Mod 下载: 来源信息没写进 mod.meta.json（{exc}）")

    def _retire_same_source(self, dest_dir: Any, *, source_url: str, file_url: str) -> list[str]:
        """把库里**同一个来源**的旧版移出（进 @BT@mod-trash@BT@，可找回）。

        用户 2026-10-03：「**对于确认下载地址一致的，要在入库的时候移出旧的**」。
        场景：同一份 Mod 重下/换新版后，库里会新旧两份并存（他今天就得手动清）。

        **判据必须"确认一致"**（见 @BT@uc_tasks.same_source@BT@）：只认 @BT@download-info.json@BT@ 里记的
        来源 / 文件网址**完全相等**（不猜名字、不比相似度）。只动 @BT@library@BT@ 里、且
        **不是刚入库的这个目录**的那些。
        """
        import json as _json
        import shutil as _shutil

        new_dir = Path(str(dest_dir)).resolve() if dest_dir else None
        if new_dir is None or not (source_url or file_url):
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
            if not uc_tasks.same_source(data, source_url=source_url, file_url=file_url):
                continue
            try:
                trash.mkdir(parents=True, exist_ok=True)
                target = trash / folder.name
                # 重名就加时间戳，绝不覆盖 trash 里已有的东西
                if target.exists():
                    target = trash / f"{folder.name}.{time.strftime('%Y%m%d-%H%M%S')}"
                _shutil.move(str(folder), str(target))
                retired.append(folder.name)
            except OSError as exc:
                launcher._append_log(self.config, f"Mod 下载: 旧版 {folder.name} 移出失败（{exc}）")
        return retired

    def _mod_download_one(self, item: dict[str, Any], dest_dir: Path) -> None:
        url = item["url"]
        if not item.get("_prefetched"):
            item["status"] = "下载中"
        speed_history: list[tuple[float, int]] = []

        # ⚠️⚠️ **「用户停了吗」这个判据必须在最前面就能用**（2026-10-04 修，用户实测）。
        # 原来 @BT@cancelled()@BT@ 定义在真正开始下载之前、也只在下载循环里被检查 ⇒ 用户在
        # **探测阶段**（「读取香蕉网信息」＝ 请求 + 下封面，各 25 秒超时）点「暂停」或「终止」
        # **完全没用**，界面上一直停在"探测中"。现在：探测前 / 探测后 / 封面 / 每个配套文件
        # 都检查，并把 @BT@cancel=@BT@ 传进那两个网络请求。
        #
        # ⚠️ 这里**直接读 @BT@self._mod_dl@BT@**（不走 @BT@session_ports@BT@）：本方法是 worker 内部
        # 逐块轮询的热路径，且单测会用一个只带 @BT@_mod_dl@BT@ / @BT@_mod_dl_lock@BT@ 的桩对象调它。
        def cancelled() -> bool:
            with self._mod_dl_lock:
                return uc_tasks.is_stopped(self._mod_dl)

        def finish_cancelled() -> None:
            """被用户停下时统一收尾：按 stop_reason 区分「已暂停 / 已终止」，不被随后的继续操作篡改。"""
            with self._mod_dl_lock:
                reason = self._mod_dl.get("stop_reason")
                paused = (reason == "pause") if reason else bool(self._mod_dl.get("pause"))
            item["status"], item["message"] = uc_tasks.stop_labels(paused)

        if cancelled():
            finish_cancelled()
            return
        # ⚠️ **必须在函数开头初始化**（2026-10-03 踩到）：它只在下面的 GameBanana 分支里被
        # 赋值，而普通 URL 直接下载不走那条路 ⇒ 后面读它就成了 @BT@UnboundLocalError@BT@，
        # 整个下载线程静默挂掉、任务永远停在"下载中"（7 个测试一起红了）。
        aux_files: list[dict[str, Any]] = []

        def progress(done: int, total: int) -> None:
            uc_tasks.progress_tick(item, speed_history, done=done, total=total,
                                   now=time.monotonic(), wall_clock=time.time())
        item["last_tick"] = time.time()

        # ── 香蕉网（GameBanana）链接：优先复用入队预取结果，否则现场拉取 ──
        banana_id = moddl.gamebanana_id(url)
        if banana_id is not None:
            events = getattr(self, "_mod_dl_prefetch_events", None) or {}
            ev = events.get(str(item.get("id") or item.get("url") or ""))
            if isinstance(ev, threading.Event):
                ev.wait(timeout=30)
            if item.get("_prefetched"):
                if item.get("_prefetch_error"):
                    return
                aux_files = list(item.get("_prefetched_aux") or [])
            else:
                ok, aux_files, was_cancelled = _prefetch.fetch_gamebanana_item(
                    self, item, banana_id, dest_dir, cancelled=cancelled, background=False)
                if was_cancelled:
                    finish_cancelled()
                    return
                if not ok:
                    return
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
            # （半成品被清、弹窗报「已终止」）。详见 @BT@moddl.download@BT@ 里那段说明。
            keep_partial=lambda: bool(self._mod_dl.get("pause")),
            log=lambda message: launcher._append_log(self.config, message))
        # ⚠️ **配套小文件一并下载**（2026-10-03）：作者单独发的 @BT@_Core.ini@BT@ 这类文件
        # 主包缺它根本不工作（实测那个 UI Mod 就是），而它一直没被下载过。
        # 失败**不算主包失败**（主包已经下好了），只记一条日志。
        downloaded_aux: list[Path] = []
        if path is not None and aux_files:
            for extra in aux_files:
                if cancelled():
                    break
                try:
                    launcher._append_log(
                        self.config,
                        f"Mod 下载: 配套文件 {extra.get('file')}（{extra.get('size')} B）")
                    aux_path, _aux_err, _aux_slow = moddl.download(
                        extra["url"], dest_dir, name=extra.get("file") or "",
                        cancel=cancelled,
                        log=lambda message: launcher._append_log(self.config, message))
                    if aux_path is not None:
                        downloaded_aux.append(Path(aux_path))
                except Exception as exc:  # noqa: BLE001 —— 配套失败不影响主包
                    launcher._append_log(
                        self.config, f"Mod 下载: 配套文件 {extra.get('file')} 失败（已忽略）：{exc}")
        if path is None:
            # 「已暂停」/「已终止」不是失败，如实标出来（用户点的，别报成错误）
            if error in ("已暂停", "已终止"):
                item["status"], item["message"] = uc_tasks.stop_labels(
                    error == "已暂停", cleaned=False)
                return
            item.update(uc_tasks.download_failed(
                error, slow=bool(slow),
                # 半成品保留了（网络断线）⇒ 这一行可以点「继续」接着下，别逼用户从 0 重来。
                # 判据与"要不要清半成品"是**同一个函数**，不另抄一份规则。
                resumable=moddl.keeps_partial(error)))
            return

        item["name"] = path.name
        item["path"] = str(path)
        item["percent"] = 100
        if not moddl.is_extractable(path.name):
            # **不去猜**：非 zip/7z/rar 一律留在临时目录，让用户自己解压（用户 2026-10-02 选的方案）
            #
            # ⚠️ **必须给出"文件在哪、要放到哪"**（2026-10-03 用户：「**下载或拖入解压失败
            # 或不支持没有弹出目标库和文件原位置，让用户手动解压**」—— 这正是那条 issue）。
            item.update(uc_tasks.manual_extract_fields(
                path=path, library_dir=self.config.library_path,
                # 注意措辞：状态叫「需手动解压」，消息里也要出现这四个字（测试与用户搜索都依赖它）
                message=_manual_extract_hint(
                    "需手动解压：这个格式不能自动解压（只支持 "
                    + " / ".join(moddl.EXTRACTABLE_SUFFIXES) + "）",
                    path, self.config.library_path)))
            return

        item["status"] = "解压中"
        try:
            with self._mod_dl_lock:      # 解压 + 入库串行
                result = self._import_archive_file(path, path.name)
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "message": msg("archive.extract_failed", error=exc)}

        if not result.get("ok"):
            # ⚠️ **下载侧的解压失败也要给出两个路径**（2026-10-03 用户：「issue 反馈的应该也是
            # 类似问题，**下载或拖入解压失败或不支持没有弹出目标库和文件原位置**」）
            item.update(uc_tasks.import_failed(
                result, fallback_path=path, fallback_dir=self.config.library_path,
                hint=_manual_extract_hint("解压失败，请手动处理", path, self.config.library_path)))
            return

        item.update(uc_tasks.import_succeeded(result))
        # **入库成功后删掉下载目录里的源包**（用户 2026-10-02：「成功入库就删掉」）——
        # 内容已经在 Mod 库里了，留着只是占空间。只删这一次下回来的那个文件，**绝不碰
        # 下载目录里别的东西**；删不掉也只是留个文件，不影响任务结果。
        try:
            if path.exists():
                path.unlink()
                item["source_removed"] = True
                launcher._append_log(self.config, f"Mod 下载: 已入库，已清理源包 {path.name}")
        except OSError as exc:
            launcher._append_log(self.config, f"Mod 下载: 源包没删掉（{exc}），留着不影响使用")
        installed = result.get("dest") or ""
        if installed:
            dest_path = Path(installed)
            for aux_path in downloaded_aux:
                try:
                    if aux_path.is_file():
                        shutil.copy2(aux_path, dest_path / aux_path.name)
                        aux_path.unlink()
                        launcher._append_log(self.config, f"Mod 下载: 配套文件已放入 {aux_path.name}")
                except OSError as exc:
                    launcher._append_log(self.config, f"Mod 下载: 配套文件 {aux_path.name} 放入失败：{exc}")
            self._finish_import_side_effects(item, dest_path)

    def _finish_import_side_effects(self, item: dict[str, Any], dest: Path) -> None:
        """入库成功后的收尾：写下载信息 → 补来源 → 移走同源旧版 → 拷封面 → **最后清缓存**。

        顺序有讲究：前面每一步都在改这个 Mod 目录（@BT@mod.meta.json@BT@、@BT@cover.jpg@BT@、还可能移走
        旧版），所以"让 Mod 列表缓存失效"必须排在**最后**（判据见 @BT@uc_tasks.needs_mods_rescan@BT@）。
        """
        # 在这个 Mod **自己的文件夹**里留一份"从哪下的、什么时候下的"
        # （用户 2026-10-02：「还有每个 mod 文件夹内都要保存下载地址、时间这些信息」）
        written = moddl.write_download_info(
            dest,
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
        # 把「从哪个页面来的 / 网站分类」写进**程序读的**那份 sidecar（@BT@mod.meta.json@BT@），
        # 这样扫描时就能带出来（@BT@core.ModInfo.source@BT@ / @BT@source_id@BT@ / @BT@site_category@BT@）。
        self._write_source_sidecar(dest, item)
        # ⚠️ **同来源的旧版自动移出**（2026-10-03 用户：「对于确认下载地址一致的，要在入库的
        # 时候移出旧的」）。动作 = 移进 @BT@mod-trash@BT@（**可找回**，不是删除），并如实记日志。
        retired = self._retire_same_source(
            dest,
            source_url=item.get("origin_url") or item.get("url") or "",
            file_url=item.get("url") or "",
        )
        if retired:
            item["retired"] = retired
            launcher._append_log(
                self.config,
                f"Mod 下载: 同来源的旧版已移出 —— {'、'.join(retired)}"
                f"（在 runtime\\backups\\mod-trash 可找回）")
        # **把香蕉网的封面存成 Mod 目录里的 @BT@cover.<ext>@BT@** —— 这样 Mod 库卡片就有图了
        # （用户 2026-10-02：「mod库也读不出图片」）。刻意**复用现成通道**：
        # @BT@core.find_cover()@BT@ 的 COVER_HINTS 里就有 "cover"，前端 @BT@loadCovers()@BT@ 会通过
        # @BT@api.get_mod_cover@BT@ 把它读出来。
        _prefetch.ensure_saved_cover(self, item, dest)
        # ⚠️ 2026-11-29 修（用户：「有图片，不重启识别不到」）：上面这几步改过库目录，
        # 而 @BT@_mods()@BT@ 的扫描结果在**解压那一刻**就缓存好了。只清缓存，不主动扫
        # （不在下载线程里做重活）。
        if uc_tasks.needs_mods_rescan(imported=True, wrote_metadata=written is not None,
                                      cover_saved=bool(item.get("cover_saved"))):
            self._invalidate_mods()
        # 如果解压时还没认出角色，利用刚写进 mod.meta.json 的站点分类与香蕉网标题补认一次
        if not item.get("group"):
            try:
                from ... import core as _core, fsutil as _fsutil
                found_mod = next((m for m in self._mods() if _fsutil.is_within(dest, m.path)), None)
                if found_mod and found_mod.group and found_mod.group != "未分类":
                    item["group"] = found_mod.group
                    item["need_confirm"] = False
                elif item.get("title"):
                    detail = _core.match_character_detail(str(item.get("title") or ""))
                    if detail.get("confidence") == "high" and detail.get("character"):
                        item["group"] = detail["character"]
                        item["need_confirm"] = False
            except Exception:  # noqa: BLE001
                pass

    def mod_download_progress(self) -> dict[str, Any]:
        """给前端轮询：任务列表 + 计数（下载中/已入库/需手动解压/失败）。

        香蕉网任务的封面图在这里转成 **data URI** 一并给前端 —— WebView2 里 @BT@file://@BT@
        读本地图片会被拦，而缩略图只有几十 KB，直接内联最省事（只转一次，结果缓存在任务上）。
        卡死判定也在这里做（前端每秒轮询必然经过），只改状态、不强行杀线程。
        """
        ports = self.session_ports
        with self._mod_dl_lock:
            state = {key: value for key, value in (ports.state.get("mod_dl") or {}).items()
                     if key != "items"}
            items = [dict(item) for item in (ports.state.get("mod_dl") or {}).get("items") or []]
            done = bool((ports.state.get("mod_dl") or {}).get("done", True))
        # **卡死检测**：有任务长时间没有任何数据往来，就判它失败（界面上必须如实收尾，
        # 不能永远挂着"进行中"）；判据与文案见 @BT@uc_tasks.stall_scan@BT@。
        for item in uc_tasks.stall_scan(items, now=time.time(),
                                        limit_seconds=moddl.MOD_DOWNLOAD_STALL_SECONDS):
            ports.observe.log(uc_tasks.stall_log(item))
        uc_tasks.fill_cover_data(items, data_uri=self._cover_data_uri)
        return uc_tasks.download_progress_payload(
            items=items, done=done, state=state, counts=moddl.summarize(items),
            downloads_dir=str(moddl.downloads_dir(self.config)),
            boost=self._download_boost_status())

    def _download_boost_status(self) -> dict[str, Any]:
        """「香蕉网高速下载」的当前状态（几连接 / 是否在加速 / 当前策略）。

        数据源：@BT@fastnet@BT@ 每次下载都会把报告存进 @BT@_STATE["last"]@BT@（含 @BT@threads@BT@ /
        @BT@boosted@BT@ / @BT@reason@BT@ / @BT@probe_mbps@BT@ / @BT@mbps@BT@）—— 任务字典里没有这些字段。
        用户 2026-10-03：「香蕉网高速下载逻辑也加进去」：前端要能如实说清"现在是不是在
        并发加速"，否则"下载很慢"这件事用户没法判断是线路问题还是没开加速。
        """
        try:
            from ... import fastnet as _fastnet

            with _fastnet._STATE_LOCK:
                last_report = dict(_fastnet._STATE.get("last") or {})
            policy = _fastnet.get_policy()
        except Exception:  # noqa: BLE001
            return {"policy": "", "last_report": {}, "threads": 0, "accelerating": False}
        threads = int(last_report.get("threads") or 0)
        return {"policy": policy, "last_report": last_report, "threads": threads,
                "accelerating": bool(last_report.get("boosted")) or threads > 1}

    def active_download_count(self) -> int:
        """还有几个下载任务在跑（关窗口的原生确认框要显示这个数字）。"""
        with self._mod_dl_lock:
            return len(downloads.active_items(self._mod_dl.get("items") or []))

    def has_active_downloads(self) -> bool:
        """有没有正在跑的下载任务 —— 关窗口前要问一句（用户 2026-10-02 要求）。"""
        return self.active_download_count() > 0

    def cancel_mod_downloads(self) -> dict[str, Any]:
        """**终止**全部下载（用户 2026-10-02：「下载需要终止和暂停按钮」）。

        置标志位，下载线程会在下一个数据块边界停下来（@BT@fastnet.Cancelled@BT@），
        半成品由 @BT@moddl@BT@ 清掉 —— 终止就是干干净净地停。
        """
        with self._mod_dl_lock:
            uc_tasks.set_stop_flags(self._mod_dl, paused=False)
            self._mod_dl["stop_reason"] = "cancel"
        self.session_ports.observe.log(uc_tasks.stop_log(paused=False))
        return {"ok": True}

    def pause_mod_downloads(self) -> dict[str, Any]:
        """**暂停**全部下载：停下但**保留断点**，下次「继续」能接着下（fastnet 支持续传）。"""
        with self._mod_dl_lock:
            uc_tasks.set_stop_flags(self._mod_dl, paused=True)
            self._mod_dl["stop_reason"] = "pause"
            status, message = uc_tasks.stop_labels(True)
            for item in (self._mod_dl.get("items") or []):
                if item.get("status") in ("等待中", "读取香蕉网信息", "下载中"):
                    item["status"] = status
                    item["message"] = message
        self.session_ports.observe.log(uc_tasks.stop_log(paused=True))
        return {"ok": True}

    def resume_mod_downloads(self) -> dict[str, Any]:
        """**继续**：清掉暂停标志，把停下的任务放回待办队列（断点续传会跳过已下的部分）。

        ⚠️ 2026-10-07 起不再"自己另起一个 worker 线程"：与 @BT@start_mod_download@BT@ 共用
        **同一套追加机制**（放回 @BT@_mod_dl_pending@BT@ + 按 @BT@_mod_dl_running@BT@ 决定要不要起线程）。
        以前两条路各写一份"重新起线程"的判断，正是 2026-10-04 那次"两个 worker 并发改
        @BT@_mod_dl@BT@ 的温床 —— 现在只有一处判定，漏判不可能发生。
        """
        ports = self.session_ports
        with self._mod_dl_lock:
            state = ports.state.get("mod_dl") or {}
            state["pause"] = False
            state["cancel"] = False
            ports.state.set("mod_dl", state)
            pending = uc_tasks.resume_plan(state.get("items") or [])
            if not pending:
                return {"ok": True, "resumed": 0}
            # @BT@done@BT@ 必须翻回 False：@BT@mod_download_progress@BT@ 靠它告诉界面"还在跑"，
            # 而 worker 结束时刚把它设成 True（不清的话界面立刻显示"已完成"）。
            state["done"] = False
            queue = ports.state.get("mod_dl_pending")
            existing_keys = {id(it) for it in queue}
            for it in pending:
                if id(it) not in existing_keys:
                    queue.append(it)
                    existing_keys.add(id(it))
            start_worker = not self._mod_dl_running
            if start_worker:
                self._mod_dl_running = True
        ports.observe.log(f"Mod 下载: 继续 {len(pending)} 个任务（断点续传）")
        if start_worker:
            threading.Thread(target=self._mod_download_worker, daemon=True).start()
        return {"ok": True, "resumed": len(pending)}

    def clear_mod_downloads(self) -> dict[str, Any]:
        """清记录（有任务正在跑时拒绝）。"""
        ports = self.session_ports
        with self._mod_dl_lock:
            items = ports.state.get("mod_dl").get("items") or []
            refused = uc_tasks.clear_refusal(len(downloads.active_items(items)))
            if refused is not None:
                return refused
            ports.state.set("mod_dl", uc_tasks.empty_queue())
            ports.state.get("mod_dl_pending").clear()
        ports.observe.log("Mod 下载: 已清除任务记录")
        return {"ok": True}

    def downloads_snapshot(self) -> dict[str, Any]:
        """下载页状态：Mod 队列 + 依赖/组件任务，归一化成同一形状。"""
        ports = self.session_ports
        with self._mod_dl_lock:
            state = ports.state.get("mod_dl") or {}
            items_ref = list(state.get("items") or [])
            mod_dl = {key: value for key, value in state.items() if key != "items"}
        # 封面转 data URI 要在**锁外**做（读文件 + base64），且写回**原对象**——
        # 与 @BT@mod_download_progress@BT@ 同一套：转换一次就缓存在任务上，下次轮询不再读盘。
        uc_tasks.fill_cover_data(items_ref, data_uri=self._cover_data_uri)
        mod_dl["items"] = items_ref
        counts = moddl.summarize(items_ref)
        with self._avatar_lock:
            avatar_task = dict(self._avatar_task) if self._avatar_task else None
        dep_view = dict(self._dep_task) if self._dep_task else None
        if dep_view is not None and dep_view.get("running"):
            from ... import fastnet as _fastnet

            dep_view["chunks"] = _fastnet.global_chunks()
        elif dep_view is not None:
            dep_view["chunks"] = []
        return downloads.snapshot(
            mod_dl=mod_dl,
            dep_task=dep_view,
            avatar_task=avatar_task,
            official_task=self._official_task,
            downloads_dir=str(moddl.downloads_dir(self.config)),
            mod_counts=counts,
        )

    def downloads_active_count(self) -> dict[str, Any]:
        """侧栏徽标用：只要数字与速度。

        刻意**不构造整份清单**（徽标每秒轮询，而清单里带着几十个任务项与封面 data URI）。
        四类任务合并口径见 @BT@uc_tasks.active_summary@BT@。
        """
        with self._mod_dl_lock:
            items = list(self.session_ports.state.get("mod_dl").get("items") or [])
            dep = self._dep_task or {}
            official = self._official_task or {}
        with self._avatar_lock:
            avatars = self._avatar_task or {}
        return {"ok": True, **uc_tasks.active_summary(
            mod_active=len(downloads.active_items(items)),
            # 与下载页同一口径：只算正在下载的项（残留速度会让徽标上的速度偏大）
            mod_speed=uc_tasks.downloading_speed(items),
            dep=dep, avatars=avatars, official=official)}

    def open_download_dir(self) -> dict[str, Any]:
        """打开下载临时目录（"需手动解压"那条提示旁边的按钮用）。"""
        target = moddl.downloads_dir(self.config)
        try:
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "message": msg("download.mkdir_failed", error=exc)}
        return self.open_path(str(target))

    def downloads_pause(self, task_id: str = "") -> dict[str, Any]:
        """下载页的「暂停」。

        目前只有 Mod 队列支持暂停/继续（依赖/组件下载是 @BT@ensure_all@BT@ 顺下来的一条流程，
        没有"停在中间"的语义）—— 所以这里对别的任务类型**如实拒绝**，而不是给个点了没反应的按钮。
        """
        refused = uc_tasks.control_refusal(task_id, kind=downloads.KIND_MODS, action="pause")
        if refused is not None:
            return refused
        return self.pause_mod_downloads()

    def downloads_resume(self, task_id: str = "") -> dict[str, Any]:
        """下载页的「继续」（同样只支持 Mod 队列，见 @BT@downloads_pause@BT@）。"""
        refused = uc_tasks.control_refusal(task_id, kind=downloads.KIND_MODS, action="resume")
        if refused is not None:
            return refused
        return self.resume_mod_downloads()

    def downloads_cancel(self, task_id: str = "") -> dict[str, Any]:
        """下载页的「终止」（同样只支持 Mod 队列，见 @BT@downloads_pause@BT@）。"""
        refused = uc_tasks.control_refusal(task_id, kind=downloads.KIND_MODS, action="cancel")
        if refused is not None:
            return refused
        return self.cancel_mod_downloads()

    def downloads_clear(self, task_id: str = "") -> dict[str, Any]:
        """下载页的「清除记录」（只清 Mod 队列，别的类型如实拒绝）。"""
        refused = uc_tasks.control_refusal(task_id, kind=downloads.KIND_MODS, action="clear")
        if refused is not None:
            return refused
        return self.clear_mod_downloads()

    # ── Mod 商城（GameBanana / 香蕉网）────────────────────────────────────────