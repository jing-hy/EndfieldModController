# SPDX-License-Identifier: AGPL-3.0-only
"""商城的两个对外错误 —— 调用方据此区分"该提示检查 VPN"还是"参数写错了"。

只放异常定义（纯数据，不碰 IO）：接口层（`store/http.py`）抛它们，用例层按纯数据 import 它们，
界面层（`api/mixins/store.py`）捕获它们并翻成人话。谁都不需要认识对方的实现。
"""
from __future__ import annotations


class StoreUnreachable(RuntimeError):
    """访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— 调用方据此提示"检查 VPN"。"""


class StoreBadRequest(RuntimeError):
    """服务端明确回了参数错误（`_sErrorCode`）。

    **这一条不该重试** —— 参数非法重试多少次都一样；正确的反应是去掉可疑参数
    （例如把 `_sSort` 拿掉、把 `_nPerpage` 夹到 50）再来一次。
    """
