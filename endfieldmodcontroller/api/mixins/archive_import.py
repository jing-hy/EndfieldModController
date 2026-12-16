# SPDX-License-Identifier: AGPL-3.0-only
"""压缩包导入：分块上传、解压、收编、依赖包导入。"""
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


from ...messages import msg
from ...usecases.session import imports as uc_imports

from .core import IMPORT_SUFFIXES, IMPORT_HARD_CAP_BYTES, IMPORT_SUFFIX_HINT, _keep_failed_import, _manual_extract_hint, _tree_digest

class ArchiveImportMixin:
    """压缩包导入：分块上传、解压、收编、依赖包导入。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def import_deps_bundle(self) -> dict[str, Any]:
        """依赖页顶部「导入依赖包…」：**离线依赖包**（`deps-bundle.zip`）的导入入口。

        用户 2026-10-12 的要求：「依赖页本来有一个导入随包 zip 的按钮，现在去掉，换成导入依赖包，
        放到最上边自动下载依赖旁边，这个适用于**连不上 github** 的，要包含**所有需要下载的**，
        然后导入了**自动配置**」。

        与 `import_assets_bundle()` 的分工：
        * **离线依赖包**（含 `deps/` 原始安装包 + `assets/`）→ 走 `offline_deps.import_deps_bundle`，
          落盘后由各安装链路的"离线源优先"自动装好（再点一次一键启动即完成配置）；
        * **旧的 `assets-bundle.zip` / 单份组件 zip**（用户手里可能还留着）→ 自动分派回
          `runtime_assets.import_bundle`，不让老包作废。

        包**不进 Release**、只作应急分发（QQ 群）—— 这一点写在包内说明与文档里。
        """
        from ... import offline_deps, runtime_assets

        picked = self.choose_path(
            directory=False,
            title="选择离线依赖包（deps-bundle.zip；不是 Mod 压缩包）",
            file_types=("Zip 压缩包 (*.zip)",),
        )
        if not picked.get("ok"):
            if picked.get("cancelled"):
                return {"ok": False, "cancelled": True, "message": "cancelled"}
            return {"ok": False, "message": picked.get("message") or msg("dialog.no_file_picked")}
        archive = str(picked.get("path") or "")
        try:
            if offline_deps.is_deps_bundle(archive):
                result = offline_deps.import_deps_bundle(
                    self.config, archive,
                    log=lambda message: launcher._append_log(self.config, f"[离线包] {message}"))
                # 用户要求：离线包导入后**直接可用**，不用再点一次组件更新/联网下载。
                # 离线索引已落盘 ⇒ 各安装链路会优先用 `_offline/` 里的原件（不联网），
                # 这里紧接着把内置组件按离线源装好；失败只记进结果、不影响已导入的暂存件。
                try:
                    applied = runtime_deps.ensure_all(
                        self.config, force=True,
                        log=lambda message: launcher._append_log(self.config, f"[离线包] {message}"))
                    installed = [item.key for item in applied
                                 if str(item.status) in ("installed", "up_to_date", "present")]
                    failed = [f"{item.key}:{item.message}" for item in applied
                              if str(item.status) == "error"]
                    result["installed"] = installed
                    # 乳摇管理器（SecondaryMotion）：离线包里若带了就一起装好，
                    # 免得依赖页导入完仍显示「缺少 ShakingBreastManager」。
                    try:
                        sbm_entry = offline_deps.entry_for(self.config, "SecondaryMotion")
                        sbm_asset = offline_deps.find_asset(
                            self.config, str((sbm_entry or {}).get("asset") or ""))
                        if sbm_asset is not None:
                            from ... import secondary_motion

                            sbm_res = secondary_motion.import_pack(
                                self.config, sbm_asset,
                                log=lambda message: launcher._append_log(
                                    self.config, f"[离线包] {message}"))
                            if sbm_res.get("ok"):
                                installed.append("SecondaryMotion")
                            else:
                                failed.append("SecondaryMotion:"
                                              + str(sbm_res.get("message") or "安装失败"))
                    except Exception as exc:  # noqa: BLE001
                        failed.append(f"SecondaryMotion:{exc}")
                    if installed:
                        result["message"] = (str(result.get("message") or "")
                                             + f"；已自动安装组件：{'、'.join(installed)}")
                    if failed:
                        result["message"] = (str(result.get("message") or "")
                                             + f"；部分组件安装失败：{'；'.join(failed)}")
                except Exception as exc:  # noqa: BLE001
                    result["message"] = (str(result.get("message") or "")
                                         + f"；自动安装组件失败：{exc}")
            else:
                # 老的随包资产包 / 单份组件 zip：走原来那条（同样逐条校验）
                result = runtime_assets.import_bundle(self.config, archive)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"导入依赖包失败：{archive} —— {exc}")
            return {"ok": False, "message": msg("archive.import_failed", error=exc, file=archive)}
        launcher._append_log(
            self.config,
            f"导入依赖包：{archive} → {result.get('message') or result.get('kind') or ''}",
        )
        return result

    def import_assets_bundle(self) -> dict[str, Any]:
        """依赖页「导入随包 zip…」：导入**依赖的随包 zip**（不是 Mod 压缩包）。

        用户 2026-10-05 要求：「**依赖页加入本地随包文件，可以导入本地的随包 zip**」，
        随后补充「**需要写明是依赖的随包 zip，而且也要检查**」。所以：
        * 文案处处点明这是**依赖组件**（Mod 压缩包走 Mod 库那条路，界面与文件框都写清楚）；
        * 导入**前**逐条校验（`runtime_assets.inspect_assets_zip`）：manifest 要能解析、
          它列出的每个文件的**全部分卷都得在包里**，缺一卷就**拒绝**并列出缺什么 ——
          避免"导入看着成功、之后解压到处报错"这种最难查的状态。

        典型场景：单文件 exe 用户本地没有 `assets\\`、从别的机器或网盘拿到了
        `assets-bundle.zip`、或从社区镜像下了单份 `nvngx_dlssnr_310.8.SF-v2.zip`。

        实现：系统原生文件选择框（只列 zip）+ `runtime_assets.import_bundle`
        （安全解包：只接受 zip 里 `assets/…` 的条目、拒绝 `..` 穿越；单份运行库则按
        fatbin 判定它属于哪个变体，落到 `assets\\nvngx\\` 的候选位）。
        """
        from ... import runtime_assets

        picked = self.choose_path(
            directory=False,
            title="选择依赖的随包 zip（assets-bundle.zip 或单个组件 zip；不是 Mod 包）",
            file_types=("Zip 压缩包 (*.zip)",),
        )
        if not picked.get("ok"):
            if picked.get("cancelled"):
                return {"ok": False, "cancelled": True, "message": "cancelled"}
            return {"ok": False, "message": picked.get("message") or msg("dialog.no_file_picked")}
        archive = str(picked.get("path") or "")
        try:
            result = runtime_assets.import_bundle(self.config, archive)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"导入本地随包文件失败：{archive} —— {exc}")
            return {"ok": False, "message": msg("archive.import_failed", error=exc, file=archive)}
        launcher._append_log(
            self.config,
            f"导入本地随包文件：{archive} → {result.get('message') or result.get('kind') or ''}",
        )
        return result

    # ⚠️ 这里原先有 `fetch_assets_bundle()`（依赖页「从 Release 下载」按钮的后端）——
    # 2026-10-05 用户要求**连按钮一起去掉**：本地没有 `assets\` 时**一键启动自己会拉**
    #（`runtime_assets.ensure_all` → `fetch_bundle`），不需要用户手点；要手动补就走
    # `import_assets_bundle()`（导入依赖的随包 zip，带逐条校验）。

    def _import_archive_file(self, archive_path: Path, name: str) -> dict[str, Any]:
        """把**已经落盘**的压缩包解压进 Mod 库，然后复用收编 + 角色归属流程。

        `import_mod_archive`（小包一次性传）与 `import_mod_finish`（大包分块传）
        都走这里，保证两条路径行为一致。

        支持 `.zip` / `.7z` / `.rar`（用户 2026-10-01 要求「增加支持拖入 7z」「rar 也要」）：
        zip 用标准库（自带 zip-slip 防护），7z/rar 交给 `dependencies.extract_archive`
        （7-Zip 优先，Windows 自带 bsdtar 兜底）。
        """
        import re
        import shutil

        suffix = Path(name).suffix.lower()
        launcher._append_log(self.config, f"导入: 开始解压 {name}（{archive_path.stat().st_size} B）")
        # ⚠️ **解压前先验完整性**（2026-10-03 补）。
        # 用户实测报过 `解压失败：Bad CRC-32 for file 'Female Images + Dark Mode/…/Endmin_HandOnCheek.dds'`
        # —— CRC-32 是 zip 给每个文件存的校验和，对不上说明**内容在传输/写入时坏了**
        #（不是 Mod 的问题、也不是解压器的错）。原来的体验是"解压到一半才炸"，
        # 用户看到一句 `BadZipFile` 不知道该重下还是该换包。
        # 现在先跑一次检查，坏了就明确说"传输过程中坏了、建议重新下载"。
        try:
            from ... import archive_check

            verdict = archive_check.verify_archive(
                archive_path,
                warn=lambda message: launcher._append_log(self.config, message),
            )
            if not verdict.get("ok"):
                launcher._append_log(
                    self.config, f"导入: {name} 完整性检查未通过（{verdict.get('kind')}）")
                # ⚠️ **必须给出"文件在哪、要解压到哪"**（2026-10-03 用户要求：
                # 「解压失败弹窗应该给出文件地址和目标地址，让用户自行解压放进去，
                #  **下载的解压也是**」）。用户拿到一个坏包时，最有用的不是"失败了"，
                # 而是**这两个路径** —— 他可以自己去别处下/修，然后手动放进去。
                # 把包**搬到用户能找到的地方**（临时目录会被 finally 清掉，
                # 直接给它的路径等于给一个马上失效的地址）
                kept = _keep_failed_import(self.config, archive_path, name)
                return {"ok": False, "integrity": verdict.get("kind"),
                        "source_path": str(kept),
                        "target_dir": str(self.config.library_path),
                        "message": _manual_extract_hint(
                            verdict.get("message") or msg("archive.corrupt_redownload"),
                            kept, self.config.library_path)}
        except Exception as exc:  # noqa: BLE001 —— 检查本身出问题不该挡住导入
            launcher._append_log(self.config, f"导入: 完整性检查出错（忽略继续）：{exc}")
        base = re.sub(r'[\\/:*?"<>|]', "_", Path(name).stem).strip() or "imported_mod"
        dest = self.config.library_path / base
        counter = 1
        while dest.exists():
            counter += 1
            dest = self.config.library_path / f"{base}_{counter}"
        # ⚠️⚠️ **解压前先处理"长路径"**（issue #12：「mod无法解压」；实测那条路径 264 字符，
        # 超过 Windows 上限 259 ⇒ 父目录建得出、文件写不进 ⇒ `[Errno 2] No such file or directory`）。
        # 不做这一步的话，解到一半才抛英文 errno，用户既不知道原因也不知道怎么办。
        _extracted = False
        if suffix == ".zip":
            try:
                from ... import longpath as _lp

                import zipfile as _zf

                with _zf.ZipFile(archive_path) as _arc:
                    _verdict = _lp.check_lengths(dest, _arc.namelist())
                if _verdict.get("too_long"):
                    launcher._append_log(
                        self.config,
                        f"导入: {name} 有 {len(_verdict['too_long'])} 个条目路径过长"
                        f"（最长 {_verdict['worst']}，上限 {_verdict['limit']}）—— 先试长路径解压")
                    dest.mkdir(parents=True, exist_ok=True)
                    _extracted = self._extract_zip_into_long(archive_path, dest)
                    if not _extracted:
                        kept = _keep_failed_import(self.config, archive_path, name)
                        return {"ok": False, "long_path": True,
                                "source_path": str(kept),
                                "target_dir": str(self.config.library_path),
                                "message": _lp.explain(dest, _verdict)}
                    launcher._append_log(self.config, "导入: 长路径解压成功")
            except Exception as exc:  # noqa: BLE001 —— 预判本身出错不该挡住导入
                launcher._append_log(self.config, f"导入: 长路径预判出错（按常规继续）：{exc}")
                _extracted = False

        try:
            dest.mkdir(parents=True, exist_ok=True)
            if _extracted:
                pass                                  # 上面已经用扩展前缀解好了
            elif suffix == ".zip":
                self._extract_zip_into(archive_path, dest)
            else:
                # 7z/rar 在**临时目录**里解，再整份搬进库：这样即使包里有
                # `../` 之类的路径逃逸，也只会落在临时目录里，进不了 Mod 库。
                # tolerate_partial：bsdtar 解部分 rar 时会为个别目录条目返回 exit 1，
                # 而文件其实已经解出来了 —— 那种情况继续导入，把原因写进日志。
                dependencies.extract_archive(
                    archive_path, dest, strip_root=True,
                    warn=lambda message: launcher._append_log(self.config, message),
                    tolerate_partial=True,
                )
        except Exception as exc:  # noqa: BLE001  （BadZipFile / RuntimeError / OSError …）
            launcher._append_log(self.config, f"导入失败（解压）: {exc}")
            shutil.rmtree(dest, ignore_errors=True)
            # ⚠️ 同上面：**给出文件地址与目标地址**，让用户能自己解压放进去
            #（2026-10-03 用户要求：「…让用户自行解压放进去，下载的解压也是」）。
            kept = _keep_failed_import(self.config, archive_path, name)
            return {"ok": False,
                    "source_path": str(kept),
                    "target_dir": str(self.config.library_path),
                    "message": _manual_extract_hint(
                        msg("archive.extract_failed", error=exc), kept, self.config.library_path)}

        # 很多 Mod 包外面还套了一层同名目录；若里面只有一个子目录且没有文件，把内容提上来，
        # 否则扫描时会把那一层当成 Mod 名、角色也识别不到。
        try:
            children = list(dest.iterdir())
            if len(children) == 1 and children[0].is_dir():
                inner = children[0]
                for item in list(inner.iterdir()):
                    shutil.move(str(item), str(dest / item.name))
                inner.rmdir()
        except OSError:
            pass

        # ⚠️ 2026-10-03 去重：dest 带 _2/_3 后缀 ⇒ 说明库里有同名目录。
        # 旧逻辑"重名就一直加后缀、从不比对内容"，于是同一个包导入两次就在库里躺两份
        # （用户反馈「去重没做好，现在莱万汀那里有两个一样的」，实测那两份 82 个文件
        # sha256 完全相同）。这里把刚解压的这份与已有那份比指纹，一样就撤掉刚建的，
        # 按"已经在库里了"返回 —— 只在**同名冲突**时才算指纹（判据见用例层 dedupe_candidate）。
        if uc_imports.dedupe_candidate(counter):
            original = self.config.library_path / base
            try:
                if original.is_dir() and _tree_digest(dest) == _tree_digest(original):
                    shutil.rmtree(dest, ignore_errors=True)
                    self.session_ports.observe.log(
                        f"导入: 「{base}」与库里已有内容完全相同，跳过重复入库（未新增文件）")
                    return uc_imports.duplicate_payload(base, original)
            except OSError as exc:
                self.session_ports.observe.log(f"导入: 重复检查失败（照常入库）: {exc}")

        self.session_ports.observe.log(
            f"导入: 解压完成 → {dest.name}，开始收编与角色识别")
        try:
            synced = self.import_manual_mods()
            # **解压进库的新目录要立刻可见**：_mods() 是有缓存的，而"收编"只处理手动放进
            # 游戏 Mods 目录的东西（found 为空时不会失效缓存）。少了这一行，下面拿到的就是
            # **导入前的旧列表** → 找不到新 Mod → 永远判定"角色已识别"，于是识别不出角色的包
            # **根本不弹角色确认窗**（2026-10-01 用户反馈的 bug）。
            self._invalidate_mods()
            mods = self._mods()
            # ⚠️ **别用字符串前缀判断"这个 Mod 是不是刚解压的那个"**（2026-10-04 修）：
            # 旧写法在库里同时存在 foo 与 foo_bar 时会命中错的那个，于是"插入了 A、界面却
            # 提示 B 的角色归属"。统一走 fsutil.is_within（resolve + is_relative_to）。
            target = next((m for m in mods if fsutil.is_within(dest, m.path)), None)
            pending = self.pending_characters()
            pending_ids = {item.get("id") for item in (pending.get("pending") or [])}
        except Exception as exc:  # noqa: BLE001
            # 收编/识别阶段出问题时**不要**让整个进程崩：把原因写进日志并如实返回
            self.session_ports.observe.log(f"导入: 收编或识别失败（文件已解压到库）: {exc}")
            return uc_imports.adopt_failed(dest, exc)
        found = uc_imports.found_row(target)
        need_confirm = bool(target is not None and target.id in pending_ids)
        self.session_ports.observe.log(
            f"导入: 完成 {dest.name}（识别={found['group'] if found else '未识别'}"
            f"，置信度={found['confidence'] if found else '-'}"
            f"，需确认={'是' if need_confirm else '否'}）")
        # 包里可能压根没有 .ini（比如拖错了文件）—— 那样它不会出现在 Mod 列表里，
        # 必须如实告诉用户（判据与文案在用例层 missing_ini_warning），
        # 否则界面只会说"已导入"，用户会以为成功了。
        return uc_imports.success_payload(
            dest_name=dest.name, dest=dest, synced=synced, found=found,
            need_confirm=need_confirm, pending_total=pending.get("total", 0))

    # ── Mod 下载（粘贴网址 → 并行下载 → 自动解压入库）──────────────────────────
    # 用户 2026-10-02 原话：「在 mod 库页按钮下面加一个 mod 下载，**下载进临时文件夹**，
    # **能解压的解压进库**，**不能解压的提示用户需要手动解压**，**并行多线程下载**」；
    # 下载源 = 「**给个输入框输入网址**」⇒ 这里收的就是用户粘贴的 http(s) 直链。

    def _extract_zip_into_long(self, archive_path: Path, dest: Path) -> bool:
        r"""用 **Win32 扩展长度前缀（`\\?\`）**把 zip 解进 `dest`，成功返回 True。

        为什么可行：Python 的 `open()` 走 `CreateFileW`，路径带上 `\\?\` 前缀时
        Win32 **跳过 MAX_PATH 检查** ⇒ 超过 260 字符也能写。**进程内生效、不改系统设置**
        （符合"零配置即用"）。逐条解、逐条校验 zip-slip，任何一步失败就整体返回 False，
        由调用方决定怎么告诉用户（不会留下半成品：解之前会先把已写文件清掉）。
        """
        import zipfile

        from ... import fsutil
        from ... import longpath as lp

        written: list[Path] = []
        try:
            with zipfile.ZipFile(archive_path) as archive:
                for info in archive.infolist():
                    member = info.filename
                    if not member or member.endswith("/"):
                        continue
                    # ⚠️⚠️ **zip-slip 校验必须用"路径语义"而不是字符串前缀**（2026-10-04 修）。
                    # 旧写法 `if not str(dest / member).startswith(str(dest))` 有两个洞：
                    #   ① `..\foobar\x.ini` 拼出来是 `…\dest\..\foobar\x.ini`，**字符串确实
                    #      以 dest 开头** ⇒ 校验通过，而实际写盘时 `..` 被解析 ⇒ 文件落到
                    #      Mod 库**外面**（甚至覆盖库里别的 Mod）；
                    #   ② 库里存在同前缀目录（`foo` 与 `foobar`）时判定也会互相串。
                    # `fsutil.safe_join` 直接拒绝绝对路径 / 盘符 / 任何 `..` 段。
                    target = fsutil.safe_join(dest, member)
                    if target is None:
                        raise ValueError(msg("archive.illegal_path", member=member))
                    # ⚠️ **每一次文件系统操作都要带扩展前缀**（2026-10-03 实测教训）：
                    # 第一次写的时候只在 `open()` 上加了前缀，而 `mkdir` 用的是普通路径
                    # ⇒ 超长时**父目录建不出来** ⇒ 整个方案失败。
                    # `pathlib` 的 `mkdir` 不会自己加前缀，所以这里显式用 `os.makedirs`。
                    target_ext = lp.extended(target)
                    parent_ext = lp.extended(target.parent)
                    os.makedirs(parent_ext, exist_ok=True)
                    with archive.open(info) as src:
                        with open(target_ext, "wb") as out:
                            while True:
                                chunk = src.read(1 << 20)
                                if not chunk:
                                    break
                                out.write(chunk)
                    written.append(target)
            return True
        except Exception:  # noqa: BLE001 —— 清理半成品后交给调用方报错
            for path in reversed(written):
                try:
                    os.unlink(lp.extended(path))
                except OSError:
                    pass
            return False

    def _extract_zip_into(self, archive_path: Path, dest: Path) -> None:
        """把 zip 解进 ``dest``，逐条做 zip-slip 校验（任何逃逸条目直接拒绝）。"""
        import zipfile

        from ... import fsutil

        with zipfile.ZipFile(archive_path) as archive:
            for member in archive.namelist():
                if fsutil.safe_join(dest, member) is None:
                    raise ValueError(msg("archive.illegal_path", member=member))
            archive.extractall(dest)

    def import_mod_begin(self, file_name: str) -> dict[str, Any]:
        """开始**分块**接收拖进来的压缩包（会话台账与"格式不支持"的说明见用例层）。

        为什么要分块：pywebview 的 js_api 参数走 WebView2 的消息通道，一次性把几十 MB
        的 base64 丢过去会**先卡住再闪退**（2026-10-01 用户实测）。前端每块 1 MB、
        逐块调用，后端追加写临时文件。
        """
        name = Path(str(file_name or "")).name
        suffix = Path(name).suffix.lower()
        if suffix not in IMPORT_SUFFIXES:
            return uc_imports.unsupported_format(
                name, hint=IMPORT_SUFFIX_HINT, library_dir=self.config.library_path)
        incoming = self.config.runtime_path / "_incoming"
        incoming.mkdir(parents=True, exist_ok=True)
        token = f"{int(time.time())}-{os.getpid()}-{abs(hash(name)) % 100000}"
        # 后缀必须带上：解压时按它选解压器（.zip → 标准库；.7z/.rar → 7-Zip / bsdtar）
        part = incoming / f"{token}{suffix}.part"
        try:
            part.write_bytes(b"")
        except OSError as exc:
            return uc_imports.temp_file_failed(exc)
        sessions = getattr(self, "_import_sessions", None)
        if sessions is None:
            sessions = {}
            self._import_sessions = sessions
        sessions[token] = uc_imports.begin_record(path=part, name=name)
        self.session_ports.observe.log(f"导入: 开始接收 {name}（分块）")
        return uc_imports.begin_payload(token, suffix)

    def import_mod_chunk(self, token: str, data_b64: str) -> dict[str, Any]:
        """接收一个分块（base64）。

        ⚠️ 这里原来卡了 600 MB 限额，2026-10-03 按用户要求去掉（那条限是"一次性 base64
        传整包"时代的产物，而分块是流式写磁盘的）；现在只留一个**防呆**上限，且一旦触发
        就彻底清理并如实说明 —— 旧实现只回一句失败、不删临时文件、不清会话，
        用户看到的就是"提示出来了，但动态一直卡在那里"。判定在用例层 too_large。
        """
        sessions = getattr(self, "_import_sessions", None) or {}
        info = sessions.get(str(token))
        if not info:
            return uc_imports.session_expired()
        try:
            blob = base64.b64decode(data_b64 or "", validate=False)
        except Exception as exc:  # noqa: BLE001
            return uc_imports.chunk_decode_failed(exc)
        try:
            with open(info["path"], "ab") as handle:
                handle.write(blob)
        except OSError as exc:
            return uc_imports.chunk_write_failed(exc)
        info["size"] += len(blob)
        if info["size"] > IMPORT_HARD_CAP_BYTES:
            self._abort_import_session(str(token), info)
            return uc_imports.too_large(
                info["size"], cap_bytes=IMPORT_HARD_CAP_BYTES, aborted=True)
        return uc_imports.received(info["size"])

    def _abort_import_session(self, token: str, info: dict[str, Any]) -> None:
        """中止一次导入：**把临时文件和会话都清干净**（2026-10-03）。

        为什么必须有它：原来超限/失败时只返回一句错误，.part 留在 runtime/_incoming 里、
        会话留在 _import_sessions —— 用户看到"提示出来了、但动态卡在那里"，磁盘上还留着半截大文件。
        """
        sessions = getattr(self, "_import_sessions", None)
        if isinstance(sessions, dict):
            sessions.pop(str(token), None)
        try:
            path = info.get("path")
            if path:
                Path(path).unlink(missing_ok=True)
        except OSError:
            pass

    def import_mod_finish(self, token: str) -> dict[str, Any]:
        """分块接收完毕：落盘完成 → 走与一次性导入完全相同的解压 + 收编流程。"""
        sessions = getattr(self, "_import_sessions", None) or {}
        info = sessions.pop(str(token), None)
        if not info:
            return uc_imports.session_expired()
        part: Path = info["path"]
        empty = uc_imports.finish_ready(part.is_file() and part.stat().st_size > 0)
        if empty:
            return empty
        # 接收期用 <token><后缀>.part 命名（半截文件一眼能认出来），但解压器是按**扩展名**
        # 挑的 —— 带着 .part 会让 7z/rar 被判成"不支持的格式"（2026-10-01 实测）。
        # 所以这里先原子改名成 <token><后缀> 再解压，最后两个名字都清掉。
        staged = part
        if uc_imports.staged_name(part.name) != part.name:
            staged = part.with_name(uc_imports.staged_name(part.name))
            try:
                part.replace(staged)
            except OSError:
                staged = part
        try:
            return self._import_archive_file(staged, str(info["name"]))
        finally:
            for candidate in {staged, part}:
                try:
                    candidate.unlink()
                except OSError:
                    pass

    def import_mod_archive(self, file_name: str, data_b64: str) -> dict[str, Any]:
        """把拖进界面的压缩包（.zip / .7z / .rar）解压进 Mod 库（**一次性传**，小包用）。

        用户需求（原话）：「如果在 Mod 库界面，能直接拖 zip 进去，然后自动解压，解析角色归属」，
        2026-10-01 追加：「需要增加支持拖入 7z」「rar 也要」。

        为什么走 base64：pywebview 拿不到拖放文件的**本地路径**（WebView2 沙箱里 File.path
        不可用），所以前端用 FileReader 读出内容再传过来。两条路的限额必须一致，判定在用例层。
        """
        name = Path(str(file_name or "")).name
        suffix = Path(name).suffix.lower()
        if suffix not in IMPORT_SUFFIXES:
            return uc_imports.unsupported_format(
                name, hint=IMPORT_SUFFIX_HINT, library_dir=self.config.library_path)
        try:
            blob = base64.b64decode(data_b64 or "", validate=False)
        except Exception as exc:  # noqa: BLE001
            return uc_imports.archive_decode_failed(exc)
        if not blob:
            return uc_imports.finish_ready(False)
        if len(blob) > IMPORT_HARD_CAP_BYTES:
            return uc_imports.too_large(len(blob), cap_bytes=IMPORT_HARD_CAP_BYTES)
        incoming = self.config.runtime_path / "_incoming"
        incoming.mkdir(parents=True, exist_ok=True)
        archive_path = incoming / name
        try:
            archive_path.write_bytes(blob)
        except OSError as exc:
            return uc_imports.temp_file_failed(exc)
        try:
            return self._import_archive_file(archive_path, name)
        finally:
            try:
                archive_path.unlink()
            except OSError:
                pass

    def import_manual_mods(self) -> dict[str, Any]:
        """把手动放进 Mods 目录的 Mod 收编进库，并在界面里标记为已开启。

        用户需求（原话）：「手动放进去的和库里的进行比对，如果库里已有，就在 UI 中
        显示那个开启，库里没有就把它放到库里，然后显示开启」。

        实现见 ``activation.import_manual_mods``：比对时先按目录名、再按 ini 里的
        namespace 特征（容忍改过名）；收编成功后会把手动目录从 Mods 移除，避免与随后
        stage 出的 ``MC_<角色>_<名字>`` 构成同角色成对（那会让游戏直接崩）。
        """
        # ⚠️ **尊重「自动收编 XXMI 里的外来 Mod」开关**（2026-11-16 修）：
        #    这个开关本来只在 launcher.launch() 里判过，而「生成控制器」/「一键启动前准备」/
        #    「导入压缩包」都直接走本方法 ⇒ 用户把开关关掉后，点一次按钮它照样把 Mods 里的
        #    外来目录复制进库并 rmtree 掉原目录（就是反馈里说的"关闭 mod 时把我的 mod 删了"）。
        #    判据放在这个唯一的收编入口，所有调用方自动一致。
        if not bool(getattr(self.config, "auto_adopt_manual_mods", True)):
            launcher._append_log(
                self.config,
                "«自动收编 XXMI 里的外来 Mod» 已关闭：Mods 目录里的外来目录保持原样（不复制、不移动）")
            return {"ok": True, "found": 0, "skipped": "switch_off",
                    "imported": [], "matched": [], "selected_added": [],
                    "actions": [], "warnings": []}
        from ... import activation

        synced = activation.import_manual_mods(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        if synced.get("found"):
            # 库内容变了，必须让扫描缓存失效，否则界面仍显示旧状态
            self._invalidate_mods()
        return synced

    # ------------------------------------------------------------------
    # 角色归属确认（匹配不确定时弹窗让用户选择）
    # ------------------------------------------------------------------
