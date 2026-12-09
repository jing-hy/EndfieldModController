# SPDX-License-Identifier: AGPL-3.0-only
"""导入会话：分段接收的**会话台账、越界与收尾判定、去重与入库结果映射**。

    api/mixins/archive_import.py   （读文件 / 解压 / 调门面 —— "怎么动手"）
                ↓ 只依赖
    usecases/session/imports.py    （本文件：只判断、只算、只拼文案，不碰 IO）

为什么有分块导入：pywebview 的 js_api 参数走 WebView2 的消息通道，一次性把几十 MB 的
base64 丢过去会**先卡住再闪退**（2026-10-01 用户实测：「拖 zip 进去会卡在解压和识别角色，
然后闪退」）⇒ 前端每块 1 MB、逐块调用，后端追加写临时文件。会话表就是
`ports.STATE_KEYS` 里登记的 `import_sessions`（会话号 → 临时文件 / 来源信息）。

⚠️ 本文件不 import 任何门面，也不 import `os` / `shutil` / `pathlib`（红线测试钉住）：
写临时文件、解压、搬目录全在接口层；这里只处理**名字、计数、判定与文案**。
"""
from __future__ import annotations

from typing import Any, Callable

#: 接收期临时文件的后缀（半截文件一眼能认出来；解压前必须摘掉）。
PART_SUFFIX = ".part"
#: 「没 .ini ⇒ 不会成为 Mod 条目」的警告（用户 2026-11-29：「只要提示 mod 可能损坏就行」）。
MISSING_INI_WARNING = "已解压到 Mod 库，但没在里面找到 .ini，Mod 包可能已损坏或不完整"


def session_expired() -> dict[str, Any]:
    """会话已经没了（进程重启 / 前端重拖）：**说清下一步**是重新拖入。"""
    return {"ok": False, "message": "导入会话已失效，请重新拖入"}


def begin_record(*, path: Any, name: str) -> dict[str, Any]:
    """新会话的台账条目（临时文件路径 + 原始名字 + 已收字节数）。"""
    return {"path": path, "name": name, "size": 0}


def begin_payload(token: str, suffix: str) -> dict[str, Any]:
    """`import_mod_begin` 的返回：会话号 + 后缀（解压器按后缀挑）。"""
    return {"ok": True, "token": token, "suffix": suffix}


def unsupported_format(name: str, *, hint: str, library_dir: Any) -> dict[str, Any]:
    """不支持的格式：**必须说清目标库在哪**（用户要自己解压放进去）。

    ⚠️ 2026-10-03 用户原话：「下载或拖入**解压失败或不支持**没有弹出**目标库**和
    **文件原位置**，让用户手动解压」。这条比"解压失败"更早触发（文件还没传完就拒了），
    所以拿不到"文件在哪"，但**目标库**是明确的 —— 而且用户拖的那个包就在他自己手上。
    """
    return {"ok": False, "target_dir": str(library_dir),
            "message": (
                f"这个格式不能自动导入（只支持 {hint}）：{name or '（没拿到文件名）'}\n\n"
                f"**它应该解压到**（把解压出来的 Mod 文件夹放进这里）：\n"
                f"  {library_dir}\n\n"
                "手动做法：把你拖进来的那个包解压，得到里面的 Mod 文件夹"
                "（如果解压出来套了好几层，保留最外层那一层），"
                "整个放进上面的目录，再回界面点「重新扫描」。")}


def received(size: int) -> dict[str, Any]:
    """一个分块写成功后的回执（前端据此画进度）。"""
    return {"ok": True, "received": size}


def too_large(size: int, *, cap_bytes: int, aborted: bool = False) -> dict[str, Any]:
    """包超了硬上限：**要么直接拒、要么中止并清理**，都必须给出下一步（先解压再拖）。

    ⚠️ 2026-10-03 去掉过 600 MB 的旧限额（那是"一次性 base64 传整包"时代的产物，
    而分块这条路是流式写磁盘的）。现在只留一个**防呆**上限；一旦触发就**彻底清理并
    如实说明** —— 旧实现只回一句失败、不删临时文件、不清会话，用户看到的就是
    "提示出来了，但动态一直卡在那里"。
    *aborted* 区分两种情形：分块收尾（已写进磁盘 ⇒ 要清理并明说）与一次性整包（还没落盘）。
    """
    limit_gb = max(1, int(cap_bytes) // (1024 ** 3))
    if aborted:
        return {"ok": False, "aborted": True,
                "message": (f"这个包太大了（已超过 {limit_gb} GB），"
                            "已中止导入并清理掉临时文件。\n"
                            "如果确实要装这么大的包，请先解压，"
                            "再把里面的 Mod 文件夹拖进 Mod 库。")}
    return {"ok": False,
            "message": (f"压缩包太大（{size / 1048576:.1f} MB），超过 {limit_gb} GB —— "
                        "这么大的包请先解压，再把里面的 Mod 文件夹拖进 Mod 库")}


def finish_ready(has_content: bool) -> dict[str, Any] | None:
    """分块收尾的判据：**一条字节都没收到**就别拿空文件去解压。"""
    if not has_content:
        return {"ok": False, "message": "没有收到文件内容"}
    return None


def staged_name(part_name: str) -> str:
    """把接收期的带后缀名摘成不带后缀的那个名字。

    解压器是**按扩展名**挑的，带着接收期后缀会让 7z/rar 被判成"不支持的格式"
    （2026-10-01 实测：拖 .7z 时报 unsupported archive format，名字里还带着临时后缀）。
    """
    if part_name.lower().endswith(PART_SUFFIX):
        return part_name[:-len(PART_SUFFIX)]
    return part_name


def dedupe_candidate(counter: int) -> bool:
    """目标目录带序号后缀 ⇒ 库里有同名目录 ⇒ **才**值得比对内容指纹。

    ⚠️ 2026-10-03（用户：「去重没做好，现在莱万汀那里有两个一样的」）：旧逻辑只做
    "重名就加后缀、从不比对内容"，于是同一个包导入两次就在库里躺两份（实测那两份
    82 个文件 sha256 完全相同）。日常导入（counter == 1）不比对，没有额外开销。
    """
    return counter > 1


def unique_folder(base: str, *, exists: Callable[[str], bool]) -> tuple[str, int]:
    """挑一个不冲突的目录名（原名 / 原名加 _2 / 原名加 _3 …），返回名字与第几次。

    *exists* 是接口层给的"目录在不在"；判断顺序留在这里（导入去重靠的正是这个 counter）。
    """
    name, counter = base, 1
    while exists(name):
        counter += 1
        name = f"{base}_{counter}"
    return name, counter


def duplicate_payload(base: str, dest: Any) -> dict[str, Any]:
    """同一个包又导入一次：**撤掉刚建的、按"已经在库里"返回**（别在库里躺两份）。"""
    return {"ok": True, "duplicate": True, "name": base, "group": "",
            "dest": str(dest),
            "message": f"「{base}」已经在 Mod 库里了（内容完全相同），这次没有重复添加。"}


def extract_blocked(*, kept: Any, library_dir: Any, message: str, **flags: Any) -> dict[str, Any]:
    """解压前被拦下（完整性不过 / 长路径）：**给出两个路径**让用户能自己解压放进去。

    用户拿到一个坏包时，最有用的不是"失败了"，而是**文件在哪、该解压到哪** ——
    他可以自己去别处下/修，然后手动放进去。包必须搬到用户找得到的地方
    （临时目录会被收尾清掉，直接给它的路径等于给一个马上失效的地址）。
    *flags* 是这条返回特有的标记（integrity / long_path），前端据此换提示。
    """
    return {"ok": False, **flags, "source_path": str(kept),
            "target_dir": str(library_dir), "message": message}


def adopt_failed(dest: Any, exc: BaseException) -> dict[str, Any]:
    """已解压但收编/识别阶段失败：**文件已经在库里**，如实说清，不把英文异常丢给前端。"""
    return {"ok": False, "dest": str(dest),
            "message": f"已解压到 Mod 库，但收编/识别失败：{exc}"}


def missing_ini_warning(found: bool) -> str:
    """库里有没有生成 Mod 条目：没生成就给一句"可能损坏"（**不去猜是哪个工具的包**）。

    包外可能压根没有 .ini（比如拖错了文件）—— 那样它不会出现在 Mod 列表里，
    只写一句绿色「已导入」会让人以为装好了、然后在服装页怎么都找不到（2026-11-29 现场）。
    """
    return "" if found else MISSING_INI_WARNING


def found_row(mod: Any) -> dict[str, Any] | None:
    """把库里的 Mod 条目收成一份普通 dict（用例层只认数据，不认识门面对象）。

    找不到（没生成条目）就回 None —— 调用方据此给警告并留空字段。
    """
    if mod is None:
        return None
    return {
        "id": getattr(mod, "id", ""),
        "name": getattr(mod, "name", ""),
        "group": getattr(mod, "group", ""),
        "confidence": getattr(mod, "char_confidence", ""),
        "candidates": list(getattr(mod, "char_candidates", ()) or ()),
        "guess": getattr(mod, "char_guess", ""),
    }


def success_payload(*, dest_name: str, dest: Any, synced: Any, found: dict[str, Any] | None,
                    need_confirm: bool, pending_total: Any) -> dict[str, Any]:
    """两条导入路径共用的成功返回（一次性整包与分块收尾必须一字不差）。

    *found* 为 None ⇒ 库里没生成 Mod 条目（多半没有 .ini），这时字段全部回空、
    warning 如实给；imported 仍是那份收编信息（没有就是 null），老前端读它不炸。
    """
    row = found or {}
    return {
        "ok": True,
        "name": dest_name,
        "dest": str(dest),
        "synced": synced,
        "group": row.get("group", ""),
        "confidence": row.get("confidence", ""),
        "candidates": list(row.get("candidates") or []),
        "need_confirm": bool(need_confirm),
        "mod_id": row.get("id", ""),
        "warning": missing_ini_warning(found is not None),
        "imported": found,
        "pending_total": pending_total,
    }


def chunk_decode_failed(exc: BaseException) -> dict[str, Any]:
    """分块 base64 解不开：说清是哪一步，并让用户重拖（别只丢一句英文异常）。"""
    return {"ok": False, "message": f"分块解码失败：{exc}（请重新拖入这个包）"}


def archive_decode_failed(exc: BaseException) -> dict[str, Any]:
    """一次性整包解码失败（小包那条老路径）。"""
    return {"ok": False, "message": f"数据解码失败：{exc}（请重新拖入这个包）"}


def chunk_write_failed(exc: BaseException) -> dict[str, Any]:
    """分块写不进临时文件（磁盘满 / 权限）：告诉用户先清一下空间再试。"""
    return {"ok": False, "message": f"写入分块失败：{exc}（检查磁盘空间后重新拖入）"}


def temp_file_failed(exc: BaseException) -> dict[str, Any]:
    """连临时文件都建不出来：多半是数据目录不可写。"""
    return {"ok": False, "message": f"创建临时文件失败：{exc}（检查数据目录是否可写）"}
