# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录净化的端口（**由用例层声明**，接口层实现，组合根注入）。

```text
usecases/gameclean/     （什么算原版、先备份还是先移走、什么时候跳过）
        ↓ 只依赖
usecases/gameclean/ports.py  （本文件：Protocol）
        ↑ 实现
adapters/gameclean_ports.py  （薄转发，零判断）
```

五个端口 = 五类"我们自己做不到、只能问外部"的事实：

* `Files`       —— 磁盘上有什么、能不能写进去（含备份清单的读写）；
* `Layout`      —— 游戏目录在哪、注入物长什么样（这套判定本来就归 ReShade 卡，
                    经它的门面转进来，净化不另立一份"像不像 proxy"的判据）；
* `Baseline`    —— 官方候选快照 / 本地原版基线 / 按基线把模块补回；
* `Processes`   —— 游戏是不是正在跑（跑着就跳过，不动用户正在用的那份）；
* `Environment` —— 版本形态（Lite）、总闸、时间戳。

⚠️ **日志出口不做端口**：它仍是调用方传进来的 `log=` 回调（与拆包前一致）。
换成端口会把日志改写到别的地方、也改掉调用方看到的那一行，属于行为变化。

⚠️ 本文件不 import `adapters/`，也不 import 任何实现：只描述形状。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致（`None` = 不记）。
Logger = Callable[[str], None] | None


class Files(Protocol):
    """文件与清单：读、写、复制、移走、列目录、算指纹、取唯一目录名。"""

    def sha256(self, path: Any) -> str: ...

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def exists(self, path: Any) -> bool: ...

    def stat_size(self, path: Any) -> int: ...

    def dir_size(self, path: Any) -> int: ...

    def list_dir(self, path: Any) -> list[Path]: ...

    def glob(self, directory: Any, pattern: str) -> list[Path]: ...

    def has_entries(self, path: Any) -> bool: ...

    def copy_tree(self, src: Any, dest: Any) -> None: ...

    def remove_tree(self, path: Any) -> None: ...

    def unlink(self, path: Any) -> None: ...

    def mkdir(self, path: Any) -> None: ...

    def resolve(self, path: Any) -> Path: ...

    def unique_sibling(self, path: Any) -> Path: ...

    def read_text(self, path: Any, *, encoding: str = "utf-8") -> str: ...

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, payload: dict[str, Any]) -> None: ...

    def write_text(self, path: Any, text: str, *, encoding: str = "utf-8",
                   newline: str | None = None) -> None: ...


class Layout(Protocol):
    """游戏目录在哪、注入物长什么样（这套判定归 ReShade 卡，这里只取结论）。"""

    def game_dir(self, config: Any, *, prefer_actual: bool = False) -> Path | None:
        """用户**实际在玩**的那份游戏目录；找不到返回 None。"""
        ...

    def scan_roots(self, game_dir: Path) -> list[Path]:
        """检查注入物时要看的目录（游戏根 + 含可执行文件的子目录，有界不递归）。"""
        ...

    def loader_proxy_modules(self) -> tuple[str, ...]:
        """会被 loader 顶替的模块名（`d3d12.dll` / `winhttp.dll` 这类）。"""
        ...

    def injector_data_names(self) -> tuple[str, ...]:
        """第三方注入器留下的配置/日志名（如 OptiScaler 那几个）。"""
        ...

    def injection_artifacts(self) -> tuple[str, ...]:
        """loader / 注入器留下的**非 DLL** 痕迹（`d3dx.ini` / `ShaderFixes` …）。"""
        ...

    def plugin_dir_name(self) -> str:
        """游戏目录里放插件 payload 的子目录名（`plugin`）。"""
        ...

    def plugin_disabled_suffix(self) -> str:
        """插件被停用时被加上的后缀（`_disabled`）——同样是残留。"""
        ...

    def proxy_origin(self, path: Any) -> str:
        """这个 DLL 的血统：空串 = 不是第三方；否则 `sbm` / `poser` / `optiscaler` /
        `third-party`（内容标记 / OptiScaler 特征 / 与系统原版不同，任一命中）。"""
        ...

    def looks_like_loader_proxy(self, path: Any) -> bool:
        """内容里带不带我们/乳摇/Poser 的 loader 标记。"""
        ...

    def looks_like_reshade_dll(self, path: Any) -> bool:
        """正文里有没有 `ReShade` / `crosire` 这类 ReShade 特征。"""
        ...

    def optiscaler_present(self, game_dir: Path) -> dict[str, Any]:
        """装了会截获 NGX 的注入器吗（`{"present": bool, "files": [...]}`）。"""
        ...


class Baseline(Protocol):
    """原版基线：官方候选快照（只读随包数据）、本地基线清单、按基线把模块补回。"""

    def candidate_snapshot_entry(self, relative: str) -> dict[str, Any] | None:
        """这个位置在**官方 CDN 上**的结论（`exists` / `size`）；没记录返回 None。"""
        ...

    def manifest(self, config: Any) -> dict[str, Any] | None:
        """本地原版基线清单（没有 = 从未采集过）。"""
        ...

    def restore_module(self, config: Any, relative: str, *, log: Logger = None) -> dict[str, Any]:
        """按基线把某个模块放回游戏目录（逐字节校验 sha256），返回 `{"ok", "sha256", ...}`。"""
        ...


class Processes(Protocol):
    """进程侧的事实。"""

    def game_running(self) -> bool:
        """游戏（或它的启动器）是不是正在跑。"""
        ...


class Environment(Protocol):
    """这台机器与这个版本形态的既成事实。"""

    def now_stamp(self) -> str:
        """备份目录名用的时间戳（`%Y%m%d-%H%M%S`）。"""
        ...

    def reshade_disabled(self, config: Any) -> bool:
        """「禁用所有 ReShade 注入」总闸（**唯一判据**，Lite 恒为 True）。

        开着就无视"启动前清除第三方注入"那个设置 —— 那是保险，不该被另一个开关关掉。
        """
        ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    layout: Layout
    baseline: Baseline
    processes: Processes
    environment: Environment
