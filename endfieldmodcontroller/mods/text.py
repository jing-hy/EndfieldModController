# SPDX-License-Identifier: AGPL-3.0-only
"""文本与标识原语：读文本、哈希、安全文件名、TSV 单元格、稳定 id、3DMigoto 变量名。

这些是纯函数（除了 `read_text` 读文件），没有"要不要做"的判断 —— 判断在
`usecases/library/`。用例层可以直接 import 本模块（纯解析，零副作用）。
"""
from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path


def read_text(path: Path) -> str:
    """Read text, tolerating a UTF-8 BOM and legacy encodings.

    ⚠️ 实现已收敛到 `fsutil.read_text_tolerant`（2026-10-04）：同一套编码容错原先在
    这里与 `config.AppConfig.load()` 处各写一份，而 **config 那份漏了容错** ——
    GBK 的 config.json 会抛 UnicodeDecodeError 让程序起不来（见 fsutil 里的说明）。
    这里保留函数名（调用点很多），只是不再自己维护编码表。
    """
    from .. import fsutil

    return fsutil.read_text_tolerant(path)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def safe_name(name: str) -> str:
    """把任意名字弄成**目录名/文件名安全**的样子。

    ⚠️ 2026-10-03 修：原来只做了一遍替换，于是组名「加载页 / 壁纸」会变成
    **`加载页 _ 壁纸`**（斜杠变下划线、两边空格原样留着）—— 既难看，又让
    `MC_加载页 _ 壁纸_xxx` 这种目录名一出现就被用户当成 bug 报上来。
    现在再压一遍空白：连续空白并成一个下划线、首尾下划线去掉。
    """
    name = re.sub(r"[^\w\-. \u4e00-\u9fff]+", "_", name.strip())
    name = re.sub(r"\s+", "_", name).strip("_")
    return name or uuid.uuid4().hex[:8]


def tsv_cell(value: object) -> str:
    """Sanitize a value for a tab-separated actions file."""
    return str(value).replace("\t", " ").replace("\r", " ").replace("\n", " ")


def stable_id(*parts: str) -> str:
    """Return a stable numeric id that fits safely in a 3DMigoto variable."""
    raw = "".join(parts)
    digest = hashlib.sha1(raw.encode("utf-8")).digest()
    value = int.from_bytes(digest[:4], "big") & 0x7FFFFFFF
    return str(value)


def normalized_var_name(text: str) -> str:
    """3DMigoto 的变量名规范化：**只把 ASCII 大写字母变小写**（其余字符原样）。

    **为什么必须有它**（2026-10-02 实测根因，一手证据）：EFMI 把变量名按小写登记 ——
    `d3dx_user.ini` 里写的是 `$\\mods\\mc_佩丽卡_佩丽卡-ol装_linyoude\\0.ini\\coat`，
    而我们的 staging 目录名是 `MC_佩丽卡_佩丽卡-OL装_linyoude`。直接拿目录名当命名空间
    写进 `controller.ini`（`$\\mods\\MC_...\\0.ini\\coat = 1`）会引用一个**不存在的变量**，
    那行赋值被 3DMigoto 静默丢弃 —— 现象就是：面板点了没反应、`mc_action_seen` 在涨
    （提交确实执行了）、但 Mod 的变量一直是 0。对照：同一段 `[CommandListMC_Commit]` 里
    `$mc_action_seen = $mc_action_seen + 1`（本命名空间、本来就小写）**生效**，
    11 个跨命名空间引用（大写）**全都没生效**。

    只处理 ASCII 是因为 3DMigoto 那边也是 C 的 `::tolower`：中文等多字节字符不受影响
    （`OL装 → ol装`，中文原样）。
    """
    return "".join(ch.lower() if "A" <= ch <= "Z" else ch for ch in text)


def absolute_var(namespace: str, var_name: str) -> str:
    """Build the 3DMigoto absolute variable reference（**名字按原样**）。

    ⚠️ **不要在这里做任何大小写规范化**（2026-10-02 更正过一次错误推断）：
      * ini 层的变量名**大小写敏感** —— Mod 里声明的是 `global persist $backSkirt = 0`，
        引用写成 `$backskirt` 会被 3DMigoto 当成**未声明变量**、那行被丢弃
        （`ini_lint` 直接报出来，对照 EFMI 官方模板 `$\\EFMIv1\\required_version` 也是**原样**）；
      * `d3dx_user.ini` 里之所以全是小写，是**持久化层**的规范化写法（3DMigoto 自己写的
        文件格式），**不能反推成"ini 里引用变量要写小写"** —— 我把这两层搞混过一次。
    """
    ns = namespace.strip("\\")
    return f"$\\{ns}\\{var_name}"


# ── 紧凑化：去掉分隔与标点，只留字母/数字/汉字（拼音写法靠它归一）───────────
# 紧凑化：去掉空格、下划线、连字符、点等一切分隔与标点，只留字母/数字/汉字。
# 目的（2026-10-01 用户要求「中文拼音也要自动识别」）：Mod 目录名里的拼音有各种写法 ——
# `ZhuangFangyi`、`zhuang_fang_yi`、`zhuang-fangyi`、`流萤 zhuang fang yi v2`，
# 只有把它们折叠成 `zhuangfangyi` 再比对，同一条别名才能全都命中。
_COMPACT_DROP_RE = re.compile(r"[^0-9a-z\u4e00-\u9fff]+")


def compact_text(text: str) -> str:
    """把文本折叠成"只有字母数字与汉字"的紧凑形式（用于拼音/下划线写法的匹配）。"""
    return _COMPACT_DROP_RE.sub("", str(text).lower())

