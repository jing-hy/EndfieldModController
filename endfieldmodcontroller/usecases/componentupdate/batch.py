# SPDX-License-Identifier: AGPL-3.0-only
"""一键更新全部组件里的**四态判断**（原本写在接口层 `api/mixins/deps.py`，卡 #42 搬进领域）。

四态：未安装 / 可更新 / 跳过（开关关着）/ 已是最新。

为什么必须搬进领域：以前这段判断写在界面接口层（乳摇 / Poser 那两大段 if/else），
于是"到底该不该装"的逻辑既不能单测、也接不进别处（发布前自检、诊断包）；
接口层只该**取数 + 报状态**。
"""
from __future__ import annotations

from typing import Any, Callable

from ...config import AppConfig
from ...messages import msg

from . import models as _models
from . import ports as _ports

Logger = Callable[[str], None] | None


def _section(report: dict[str, Any], key: str) -> dict[str, Any]:
    return (report or {}).get(key) or {}


def secondary_motion_intent(report: dict[str, Any]) -> _models.UpdateIntent:
    """乳摇插件这次该怎么动（「没装就装上」+「有新版就更新」）。

    以前只判 `update_available`，于是本机**根本没装**时反被判成"已是最新"，
    用户看到的却是"未找到工具目录"。
    """
    row = _section(report, "secondary_motion")
    return _models.decide(
        str(row.get("current") or ""),
        str(row.get("latest") or ""),
        available=bool(row.get("update_available")),
        key="secondary_motion",
    )


def poser_intent(report: dict[str, Any], *, enabled: bool = True) -> _models.UpdateIntent:
    """Endfield Poser 这次该怎么动（开关关着 ⇒ 跳过）。"""
    row = _section(report, "poser")
    return _models.decide(
        str(row.get("current") or ""),
        str(row.get("latest") or ""),
        available=bool(row.get("update_available")),
        enabled=enabled,
        key="poser",
    )


def eff_intent(report: dict[str, Any], *, enabled: bool = True) -> _models.UpdateIntent:
    """EFF 这次该怎么动（开关关着 ⇒ 跳过）。"""
    row = _section(report, "eff")
    return _models.decide(
        str(row.get("current") or ""),
        str(row.get("latest") or ""),
        available=bool(row.get("update_available")),
        enabled=enabled,
        key="eff",
    )


def run_component_updates(ports: _ports.Ports, config: AppConfig, report: dict[str, Any], *,
                          dry_run: bool = False, log: Logger = None) -> list[dict[str, Any]]:
    """按四态把乳摇 / Poser 处理掉，逐项返回 `{key, status, message}`。

    * `dry_run` 只报状态、一个字节都不下；
    * Poser 的开关在 **dry_run 之后**才生效（原实现就是这个顺序：先报"待安装/可更新"，
      真正动手时才因开关关着而跳过）—— 别调换，否则界面上的预演结果会与原来不一致。
    """
    results: list[dict[str, Any]] = []

    sm_enabled = True if dry_run else bool(getattr(config, "secondary_motion_injection", True))
    sm = secondary_motion_intent(report)
    url = str(_section(report, "secondary_motion").get("download_url") or "")
    if not sm_enabled:
        results.append({"key": "secondary_motion", "status": _models.STATUS_SKIP,
                        "message": msg("componentupdate.switch_off")})
    elif sm.needs_work and url:
        if dry_run:
            results.append({"key": "secondary_motion", "status": sm.status, "message": sm.message})
        else:
            outcome = _install_secondary(ports, config, url, log)
            results.append({
                "key": "secondary_motion",
                "status": ((_models.STATUS_DONE_INSTALL if sm.action == "install"
                            else _models.STATUS_DONE_UPDATE)
                           if outcome.get("ok") else _models.STATUS_FAILED),
                "message": outcome.get("message") or outcome.get("note", ""),
            })
    elif sm.needs_work and not url:
        results.append({"key": "secondary_motion", "status": _models.STATUS_FAILED,
                        "message": msg("componentupdate.no_download_url")})
    else:
        sm_row = _section(report, "secondary_motion")
        if not sm_row:
            results.append({"key": "secondary_motion", "status": _models.STATUS_FAILED,
                            "message": msg("componentupdate.upstream_missing")})
        else:
            results.append({"key": "secondary_motion", "status": _models.STATUS_LATEST,
                            "message": f"v{str(sm_row.get('current') or '?')}"})

    enabled = True if dry_run else bool(getattr(config, "poser_injection", True))
    poser = poser_intent(report, enabled=enabled)
    if poser.needs_work:
        if dry_run:
            results.append({"key": "poser", "status": poser.status, "message": poser.message})
        else:
            outcome = ports.installers.ensure_poser_pack(config, log)
            results.append({
                "key": "poser",
                "status": (_models.STATUS_DONE_INSTALL if outcome.get("ok")
                           else _models.STATUS_FAILED),
                "message": str(outcome.get("message") or outcome.get("version") or ""),
            })
    elif poser.action == "skip":
        results.append({"key": "poser", "status": _models.STATUS_SKIP, "message": poser.message})
    else:
        row = _section(report, "poser")
        if not row:
            results.append({"key": "poser", "status": _models.STATUS_FAILED,
                            "message": msg("componentupdate.upstream_missing")})
        else:
            results.append({"key": "poser", "status": _models.STATUS_LATEST,
                            "message": str(row.get("latest") or row.get("current") or "?")})

    eff_enabled = True if dry_run else bool(getattr(config, "eff_injection", True))
    eff_item = eff_intent(report, enabled=eff_enabled)
    if eff_item.needs_work:
        if dry_run:
            results.append({"key": "eff", "status": eff_item.status, "message": eff_item.message})
        else:
            outcome = ports.installers.ensure_eff_pack(config, log)
            results.append({
                "key": "eff",
                "status": (_models.STATUS_DONE_INSTALL if outcome.get("ok")
                           else _models.STATUS_FAILED),
                "message": str(outcome.get("message") or outcome.get("version") or ""),
            })
    elif eff_item.action == "skip":
        results.append({"key": "eff", "status": _models.STATUS_SKIP, "message": eff_item.message})
    else:
        row = _section(report, "eff")
        if not row:
            results.append({"key": "eff", "status": _models.STATUS_FAILED,
                            "message": msg("componentupdate.upstream_missing")})
        else:
            results.append({"key": "eff", "status": _models.STATUS_LATEST,
                            "message": str(row.get("latest") or row.get("current") or "?")})
    return results


def _install_secondary(ports: _ports.Ports, config: AppConfig, url: str,
                       log: Logger) -> dict[str, Any]:
    from . import install as _install

    return _install.update_secondary_motion(ports, config, url=url, log=log)
