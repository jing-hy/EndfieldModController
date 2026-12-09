# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库的异常类型（接口层与领域共用同一批类型对象）。

为什么集中在这里：`PathGuardError` 由路径守卫抛、`IniParseError` 由 ini 解析抛，
而门面要 `from endfieldmodcontroller import core` 后按 `core.PathGuardError` 捕获它们
（调用方与测试都这么写）。集中一份、门面 re-export 同一个类，`except` 才接得住。
"""
from __future__ import annotations


class EndfieldModControllerError(Exception):
    """Base class for PoC errors."""


class PathGuardError(EndfieldModControllerError):
    """Raised when a write would touch a forbidden path."""


class IniParseError(EndfieldModControllerError):
    """Raised when an ini file cannot be parsed safely."""

