# SPDX-License-Identifier: AGPL-3.0-only
"""下载用例：**唯一顺序**只写在这一个文件里。

    清洗地址 → 推断文件名 → 选落点 → 下载 → 按内容补后缀 → 判定能否解压 → 交回调用方入库

三个代价观（都来自用户的真实报障，别当成风格问题）：
* **失败要清干净**，包括断点续传的 sidecar（2026-10-04 审计：只删工作文件会落一个坏包、
  而且报成功）；
* **暂停保留断点、终止不保留**，判据必须在**取消那一刻**现读（2026-10-06 用户：
  「我按的是暂停，弹窗告诉我终止了，而且清除半成品」）；
* **慢不等于坏**：这条失败算不算"网太慢"要单独认出来（前端据此弹"建议开 VPN"）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...moddownload.constants import MOD_DOWNLOAD_DEAD_MBPS, Stopped

from . import errors as _errors
from . import formats as _formats
from . import ports as _ports
from . import urls as _urls

Progress = Callable[[int, int], None] | None
Logger = Callable[[str], None] | None

#: 用户主动停下时回给调用方的那两个词（**不是失败**，界面照它标「已暂停 / 已终止」）。
STOP_PAUSED = "已暂停"
STOP_TERMINATED = "已终止"


def resolve_policy(ports: _ports.Ports, parallel: bool | None) -> str:
    """把"调用方要不要并行"与"用户在设置里的档位"合成一个档位字符串。

    ⚠️ **auto 不许被改写成 always**（2026-12-03 的现场）：fastnet._parallel_gate 对
    always 是直接放行、跳过香蕉网的禁分块门禁，于是 32 路 Range 拿回 0 字节。
"""
    user = str(ports.transfers.policy() or "auto")
    return "never" if (parallel is False or user == "never") else user


def resolve_target(ports: _ports.Ports, dest_dir: Any, url: str, name: str = "") -> Path:
    """定落点：**已知真实文件名优先**（香蕉网 API 的 _sFile），否则从 URL 推。

    下载地址常常不含文件名（/dl/1820618），不带上报到名字就会落成"一个没有后缀的数字"。
"""
    directory = Path(dest_dir)
    ports.files.make_dirs(directory)
    chosen = name or _urls.file_name_from(ports, url)
    return Path(ports.files.unique_path(directory, chosen))


def _keep_partial_now(keep_partial: bool | Callable[[], bool]) -> bool:
    """**取消那一刻**现读"是不是暂停"（传值等于快照，那是 2026-10-06 那个 bug）。"""
    value = keep_partial() if callable(keep_partial) else keep_partial
    return bool(value)


def download(ports: _ports.Ports, url: str, dest_dir: Any, *, progress: Progress = None,
             timeout: int = 600, log: Logger = None, name: str = "",
             parallel: bool | None = None, cancel: Any = None,
             keep_partial: bool | Callable[[], bool] = False
             ) -> tuple[Path | None, str, bool]:
    """把 url 下到 dest_dir；返回 (路径, 错误信息, 是否"网太慢/连不上")。

    下载引擎不在本模块：dependencies._http_get → fastnet.download（分块并发、镜像线路、
    断点续传与校验都在那条链里），这里只决定"叫什么名字、失败怎么收尾、下完补不补后缀"。

    *keep_partial* 收**可调用**才准：用户是在下载**已经跑起来之后**才点暂停的，
    传值就等于把进入函数时的快照当成了"这一秒的选择"。
"""
    target = resolve_target(ports, dest_dir, url, name)
    try:
        ports.transfers.transfer(
            url, target, progress=progress, timeout=timeout, log=log,
            policy=resolve_policy(ports, parallel), dead_mbps=MOD_DOWNLOAD_DEAD_MBPS,
            cancel=cancel)
    except Stopped:
        # 暂停**保留**半成品（.mcdownload / .parts）以便「继续」时断点续传；终止**清干净**。
        paused = _keep_partial_now(keep_partial)
        if not paused:
            ports.paths.discard_partial(target, log=log)
        if log:
            log(f"下载已{'暂停（保留断点）' if paused else '终止'}：{target.name}")
        return None, (STOP_PAUSED if paused else STOP_TERMINATED), False
    except Exception as exc:  # noqa: BLE001 —— 网络/校验/磁盘，一律如实回报
        message = str(exc)
        # ⚠️ 2026-12-12：**网络类失败保留半成品**（断点接着下），只有"内容不对"才清。
        # 见 `_errors.keeps_partial`：旧口径"失败一律清干净"会让每次断线都从 0 重来。
        if _errors.keeps_partial(message):
            if log:
                log(f"下载失败 {url}：{message} —— 已下的部分留着，点「继续」能接着下")
        else:
            ports.paths.discard_partial(target, log=log)
            if log:
                log(f"下载失败 {url}：{message}")
        return None, message, _errors.looks_like_slow(message)

    renamed = _formats.ensure_known_suffix(ports, target)
    if renamed != target and log:
        log(f"按内容识别为 {renamed.suffix}：{target.name} → {renamed.name}")
    target = Path(renamed)
    if log:
        log(f"下载完成 {target.name}（{ports.files.stat_size(target)} B）")
    return target, "", False


def is_manual_extraction(path: Any) -> bool:
    """这一份**不能**自动解压吗？（非 zip/7z/rar ⇒ 留给用户自己解压，不猜）"""
    return not _formats.is_extractable(Path(str(path)).name)
