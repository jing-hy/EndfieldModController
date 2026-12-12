# SPDX-License-Identifier: AGPL-3.0-only
"""XXMI 设置文件的签名密钥维护。"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from ..messages import msg

from . import errors as _errors

def ensure_xxmi_signing_key(config_path: Path) -> dict[str, Any]:
    """确保 XXMI 的签名密钥**和** `Security.user_signature` 都在；缺了就生成一对。

    **为什么必须连 `user_signature` 一起设**（2026-09-29 读 XXMI 源码确认）：
    `xxmi_launcher/core/config_manager.py` 的 `AppConfigSecurity.__init__` 逻辑是

        if public_key is None or not verify(Config.Security.user_signature, ...):
            generate_key_pair(); write_key_pair(keys_path)
            Config.Security.user_signature = sign(os.getlogin())

    也就是说：**只要 `user_signature` 校验不过，XXMI 一启动就会自己重新生成一对密钥**。
    我们之前**只生成了密钥对、没设 `user_signature`**，于是 XXMI 一启动就换掉密钥，
    我们写下的所有 `*_signature` 全部作废 → 它再弹「Failed to validate unsecure
    settings!」→ 用户一点 Reset，`extra_libraries` / `enabled` / `game_folder` 全被
    清空 —— 这就是空环境「注入失败」的真相。

    密钥与签名格式与 XXMI 完全一致：**ECDSA(P-384)**、base64 文本包装的 **DER**、
    **SHA-256**；`user_signature` 签的是 `os.getlogin()`。
    """
    security_dir = config_path.parent / "Resources" / "Security"
    key_file = security_dir / "private_key.der"
    pub_file = security_dir / "public_key.der"
    try:
        import base64
        import os

        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
    except ImportError as exc:  # pragma: no cover
        return {"ok": False, "generated": False,
                "message": msg("launch.signing_crypto_missing", error=exc)}

    data: dict[str, Any] = {}
    if config_path.is_file():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {}
    security_block = data.setdefault("Security", {})
    if not isinstance(security_block, dict):
        security_block = {}
        data["Security"] = security_block

    if key_file.is_file() and pub_file.is_file() and str(security_block.get("user_signature") or ""):
        return {"ok": True, "generated": False,
                "message": msg("launch.signing_key_exists")}

    try:
        login = os.getlogin()
    except OSError:                       # 某些服务/无控制台环境会失败
        login = os.environ.get("USERNAME") or ""
    if not login:
        return {"ok": False, "generated": False,
                "message": msg("launch.signing_no_username")}

    try:
        security_dir.mkdir(parents=True, exist_ok=True)
        key = ec.generate_private_key(ec.SECP384R1())
        private_der = key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        public_der = key.public_key().public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        key_file.write_bytes(base64.b64encode(private_der))
        pub_file.write_bytes(base64.b64encode(public_der))
        # 关键：连 user_signature 一起写，否则 XXMI 启动时会重新生成密钥、把我们写的签名全废掉
        security_block["user_signature"] = base64.b64encode(
            key.sign(login.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
        ).decode("ascii")
        config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError) as exc:
        return {"ok": False, "generated": False,
            "message": msg("launch.signing_key_generate_failed", error=exc)}
    return {"ok": True, "generated": True,
            "message": msg("launch.signing_key_generated", dir=security_dir)}


def sign_xxmi_setting(config_path: Path, value: str) -> str:
    """用 XXMI 自己的私钥给「危险设置」的值签名。

    XXMI 把 ``extra_libraries`` / ``unsafe_mode`` / ``custom_launch`` 等标为
    *unsecure settings*：值本身 + 一个 ``*_signature``。校验不过时 XXMI 会弹
    「Failed to validate unsecure settings! [Reset] [Keep]」——点 Reset 会**清空设置**
    （注入列表没了 → ReShade 不注入 → 游戏闪退），所以程序改写后必须自己补签名。

    实测算法：ECDSA(P-384, SHA-256)，待签内容 = 字段值原样，签名 = base64(DER)。
    密钥文件 ``Resources\\Security\\private_key.der`` 是 **base64 文本包装的 DER**。
    """
    try:
        import base64

        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
    except ImportError as exc:  # pragma: no cover
        raise _errors.LaunchError(msg("launch.signing_crypto_missing_apply")) from exc
    key_file = config_path.parent / "Resources" / "Security" / "private_key.der"
    if not key_file.is_file():
        # 便携包里不带这对密钥；空环境因此写不进注入库（2026-09-29 实测）。
        # XXMI 用同目录的 public_key.der 校验，所以缺了就自己生成一对。
        ensure_xxmi_signing_key(config_path)
    if not key_file.is_file():
        raise _errors.LaunchError(msg("launch.signing_key_missing", key_file=key_file))
    der = base64.b64decode(key_file.read_bytes().strip())
    key = serialization.load_der_private_key(der, None)
    signature = key.sign(value.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
    return base64.b64encode(signature).decode("ascii")
