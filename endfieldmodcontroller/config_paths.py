# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**纯路径推导**：resolve、是否在根内、旧数据根拆分、"写配置前"的相对化。

零 IO、零判断分支依赖本机环境（只用 pathlib 的字符串形态运算），因此可以纯函数单测；
需要问"磁盘上到底有没有"的地方一律在用例层经端口（2026-12-08 v2 重构 · 卡「配置与路径」）。

拆出来的是**规则**，不是入口：`AppConfig` 的路径属性仍然按旧名对外，内部转调这里 ——
这样"根内→相对、根外→绝对"这条判据只有一份，不会在十几个属性里各写一遍。
"""
from __future__ import annotations

from pathlib import Path

from .config_defaults import DATA_ROOT_MARKERS


def data_root_of(config_path: Path | str) -> str:
    """配置文件的目录就是**数据根**（config.json / runtime / library 的所在地）。"""
    return str(Path(config_path).resolve().parent)


def resolve_path(base_dir: Path | str, value: str | Path) -> Path:
    """把配置里的路径解析成绝对路径：绝对路径原样规范化，相对路径按**数据根**展开。"""
    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (Path(base_dir) / path).resolve()


def within(root: Path | str, path: Path | str) -> bool:
    """`path` 是否落在 `root` 里面（data_root 搬迁判据、目录创建护栏都要用）。"""
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (OSError, ValueError):
        return False


def data_root_split(value: Path | str) -> tuple[str, Path | None]:
    """把"某个数据根里的绝对路径"拆成（相对数据根的尾部, 疑似数据根本身）。

    例：`D:\\应用\\zmd_mod管理\\runtime\\secondary_motion`
        → (`runtime/secondary_motion`, `D:\\应用\\zmd_mod管理`)
    认不出布局特征时返回 `("", None)`。

    ⚠️ 取**最左边**那个标志段，不能取最右边的：数据根布局总是从第一个
    `runtime` / `library` / `mod-backup` / `assets` 段开始。取最右边会把
    `<数据根>\\library\\mod-backup` 拆成 (`mod-backup`, `<数据根>\\library`)，于是
    "Mod 备份目录"被误当成"旧数据根残留"改写掉，绕过"备份不许落在库内"的检查
    （单测 `test_backup_dir_inside_library_is_refused` 抓到过）。
    """
    parts = Path(value).parts
    for index, part in enumerate(parts):
        if part.lower() in DATA_ROOT_MARKERS:
            tail = "/".join(parts[index:])
            prefix = Path(*parts[:index]) if index else None
            return tail, prefix
    return "", None


def data_root_tail(value: Path | str) -> str:
    """只要"相对数据根的尾部"（目录创建护栏用）。"""
    return data_root_split(value)[0]


def store_relative(base_dir: Path | str, value: str | Path) -> str:
    """把"程序自己算出来的路径"按**配置该有的存法**归一化（`AppConfig.store_path` 的规则）。

    * 落在**数据根里**的 → 存**相对路径**：数据根改名/搬家后天然跟随，不会变成指向
      旧目录的死路径（2026-10-02 群反馈：「我把主路径改了文件名，然后他没识别出来」）；
    * 落在数据根外的（你自己那份 XXMI、游戏目录、外部 Mod 库…）→ **原样保留**绝对路径。

    凡是"把程序算出来的路径写进配置"的地方都该过这一道，别再直接写 `str(path)`。
    """
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        path = Path(text).expanduser()
        if path.is_absolute():
            return path.resolve().relative_to(Path(base_dir).resolve()).as_posix()
    except (OSError, ValueError):
        return text
    return text


def is_under(base_dir: Path | str, value: str | Path, root: Path | str) -> bool:
    """`value`（配置里的路径）解析后是否落在 `root` 下（解析失败按"不在"处理）。"""
    text = str(value or "").strip()
    if not text:
        return True
    try:
        resolve_path(base_dir, text).relative_to(Path(root).resolve())
        return True
    except (OSError, ValueError):
        return False
