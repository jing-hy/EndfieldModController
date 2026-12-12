# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载**用例层**的行为（不联网、不碰真实磁盘状态，端口全用假实现）。

拆包（2026-12-12 卡 #45）之后，判断从 `moddl.py` 搬进了 `usecases/moddl/`：
收哪些地址、文件名怎么推、能不能自动解压、这条失败算不算网太慢、香蕉网分类怎么定、
下载失败要清哪些东西。这里逐条钉住它们**不依赖**网络与真实下载引擎。

⚠️ 端口由 `tests/support/fakes.py` 按 Protocol 生成：默认返回 None/list/空串，
需要哪个方法就给哪个方法传实现（比 monkeypatch 真实现稳，也不会因实现改名整片变红）。
"""
from __future__ import annotations

from pathlib import Path

from support.fakes import fake_moddl_ports

from endfieldmodcontroller.moddownload.constants import Stopped
from endfieldmodcontroller.usecases.moddl import download as uc_download
from endfieldmodcontroller.usecases.moddl import errors as uc_errors
from endfieldmodcontroller.usecases.moddl import formats as uc_formats
from endfieldmodcontroller.usecases.moddl import gamebanana as uc_gamebanana
from endfieldmodcontroller.usecases.moddl import urls as uc_urls


def _url_parts(url: str) -> tuple[str, str, str]:
    """最小可用的 URL 拆解（用例层只关心 scheme / host / path 三段）。"""
    scheme, sep, rest = str(url).partition("://")
    if not sep:
        return "", "", str(url)
    host, _, path = rest.partition("/")
    path = "/" + path
    path = path.split("?")[0].split("#")[0]          # urlsplit 的 path 不含 query/fragment
    return scheme, host, path


def _urls_ports(**overrides):
    """只管地址两件事（拆解 + 反解）的假端口。"""
    base = {"url_parts": _url_parts, "unquote": lambda text: text.replace("%20", " ")}
    base.update(overrides)
    return fake_moddl_ports(naming=base)


def test_parse_urls_keeps_only_http_and_https():
    """只收 http/https：file: / ftp: 一律丢掉，免得下载变成从本机任意路径取文件。"""
    text = (
        "https://a.example/x.zip\nhttp://b.example/y.7z\n"
        "file:///C:/windows/calc.exe\nftp://c/z.zip\n不是网址"
    )
    ports = _urls_ports()
    assert uc_urls.parse_urls(ports, text) == ["https://a.example/x.zip", "http://b.example/y.7z"]
    assert uc_urls.parse_urls(ports, "") == []
    assert uc_urls.parse_urls(ports, ["https://d.example/1.rar", "nope"]) == [
        "https://d.example/1.rar"]


def test_parse_urls_dedupes_and_keeps_order():
    """同一链接只留一件、且保持用户输入顺序（商城里连点两下不该下两份）。"""
    ports = _urls_ports()
    text = "https://a.example/x.zip, https://b.example/y.zip  https://a.example/x.zip"
    assert uc_urls.parse_urls(ports, text) == ["https://a.example/x.zip",
                                               "https://b.example/y.zip"]


def test_file_name_from_url_and_hash_fallback():
    """从 URL 末段推名：去 query、还原 %xx、清非法字符；推不出给 mod_<hash8>。"""
    ports = _urls_ports()
    assert uc_urls.file_name_from(ports, "https://a.example/Some%20Mod.zip?t=1") == "Some Mod.zip"
    assert uc_urls.file_name_from(ports, "https://a.example/dir/") == "dir"
    assert uc_urls.file_name_from(ports, "https://a.example/").startswith("mod_")
    assert "/" not in uc_urls.file_name_from(ports, "https://a.example/a:b*c?.zip")


def test_suffix_less_direct_link_gets_suffix_from_content():
    """无后缀直链（香蕉网 /dl/<id>）按**内容**补后缀，否则整个包会被判「需手动解压」。"""
    renamed: list[tuple[str, str]] = []

    def _rename(path, suffix):
        renamed.append((Path(path).name, suffix))
        return Path(str(path) + suffix)

    ports = fake_moddl_ports(sniff={
        "sniff_suffix": lambda path: ".rar",
        "rename_with_suffix": _rename,
    })
    got = uc_formats.ensure_known_suffix(ports, Path("1820618"))
    assert got.name == "1820618.rar", "认得出 RAR5 就必须补上后缀"
    assert renamed == [("1820618", ".rar")]


def test_known_suffix_is_never_renamed():
    """已经有 zip/7z/rar 后缀的不改名（一次多余的重命名就是一次磁盘风险）。"""
    ports = fake_moddl_ports(sniff={
        "sniff_suffix": lambda path: ".7z",
        "rename_with_suffix": lambda path, suffix: Path(str(path)),
    })
    assert uc_formats.ensure_known_suffix(ports, Path("a.zip")).name == "a.zip"
    assert not ports.calls.get(("sniff", "rename_with_suffix"))


def test_unrecognised_content_stays_manual():
    """内容也认不出 ⇒ 不猜：如实判需手动解压。"""
    ports = fake_moddl_ports(sniff={"sniff_suffix": lambda path: ""})
    assert uc_formats.ensure_known_suffix(ports, Path("demo.pak")).name == "demo.pak"


def test_is_extractable_matches_import_suffixes():
    """能自动解压的只有 zip / 7z / rar（大小写不敏感）—— 与拖入导入的口径一致。"""
    assert uc_formats.is_extractable("a.zip")
    assert uc_formats.is_extractable("b.7z")
    assert uc_formats.is_extractable("c.RAR")
    assert not uc_formats.is_extractable("d.pak")
    assert not uc_formats.is_extractable("noext")


def test_slow_network_error_is_recognised():
    """慢到被放弃要能和文件坏了分开：前者前端弹「建议开 VPN」。"""
    real = ("<urlopen error 所有线路都失败 → 直连: 探测速度仅 0.01 MB/s"
            "（低于 0.3 MB/s 可用线），放弃这条线路>")
    assert uc_errors.looks_like_slow(real)
    assert uc_errors.looks_like_slow("<urlopen error timed out>")
    assert uc_errors.looks_like_slow("HTTP Error 403: Forbidden")
    assert not uc_errors.looks_like_slow("sha256 校验失败（期望 ab…，实际 cd…）")
    assert not uc_errors.looks_like_slow("")


def test_gamebanana_id_only_accepts_mod_pages():
    """只认 Mod 页面；/dl/<文件id> 是直链（拿文件 id 查 API 只会 404）。"""
    ports = _urls_ports()
    assert uc_gamebanana.gamebanana_id(ports, "https://gamebanana.com/mods/721442") == 721442
    assert uc_gamebanana.gamebanana_id(
        ports, "https://www.gamebanana.com/mods/download/721442") == 721442
    assert uc_gamebanana.gamebanana_id(ports, "https://gamebanana.com/dl/1834155") is None
    assert uc_gamebanana.gamebanana_id(ports, "https://example.com/mods/721442") is None


def test_gamebanana_category_three_roots():
    """根分类只有三个，且**不许硬编码叶子**（叶子会随新角色增长）。"""
    skin = uc_gamebanana.category({
        "_aCategory": {"_idRow": 47395, "_sName": "Arcane"},
        "_aSuperCategory": {"_idRow": 42770, "_sName": "Operators"},
    })
    assert skin["root"] == "Skins"
    assert skin["path"] == "Skins / Operators / Arcane"
    weapon = uc_gamebanana.category({
        "_aCategory": {"_idRow": 42772, "_sName": "Weapons"},
        "_aSuperCategory": {"_idRow": 35464, "_sName": "Skins"},
    })
    assert (weapon["root"], weapon["path"]) == ("Skins", "Skins / Weapons")
    ui = uc_gamebanana.category({"_aCategory": {"_idRow": 42706, "_sName": "UI"},
                                 "_aSuperCategory": {}})
    assert (ui["root"], ui["path"]) == ("UI", "UI")
    other = uc_gamebanana.category({"_aCategory": {"_idRow": 42780, "_sName": "Other/Misc"},
                                    "_aSuperCategory": {}})
    assert (other["root"], other["path"]) == ("Other/Misc", "Other/Misc")


def test_gamebanana_category_unknown_is_not_guessed():
    """没见过的分类 id ⇒ 如实留空（宁可不显示，也不能显示错）。"""
    got = uc_gamebanana.category({
        "_aCategory": {"_idRow": 999999, "_sName": "Weird Stuff"},
        "_aSuperCategory": {},
    })
    assert (got["root"], got["path"]) == ("", "Weird Stuff")
    for data in ({}, {"_aCategory": None, "_aSuperCategory": None}, {"_aCategory": "x"}):
        assert uc_gamebanana.category(data)["root"] == "", "输入 %r" % (data,)


def test_split_mod_files_prefers_required_ids():
    """给了这一版要下的文件 id 就只认它们（不把同页别的大包顺手拖下来）。"""
    files = [
        {"id": 1, "file": "old_131.zip", "size": 86_833_333, "added": 100, "aux": False},
        {"id": 2, "file": "changescreens_182.zip", "size": 957_109_937, "added": 200,
         "aux": False},
        {"id": 3, "file": "_core_2.zip", "size": 275, "added": 300, "aux": True},
    ]
    main, aux = uc_gamebanana.split_mod_files(files, [2, 3])
    assert main is not None and main["file"] == "changescreens_182.zip"
    assert [f["file"] for f in aux] == ["_core_2.zip"]


def _file_ports():
    """只管落点与目录的假端口（真磁盘动作一律不碰）。"""
    return {
        "make_dirs": lambda directory: None,
        "unique_path": lambda directory, name: Path(directory) / name,
        "stat_size": lambda path: 0,
    }


def _download_ports(transfers: dict, paths: dict):
    """下载用例要的三件：档位与下载、落点、清理（URL 拆解给最小实现）。"""
    return fake_moddl_ports(transfers=transfers, files=_file_ports(), paths=paths,
                            naming={"url_parts": _url_parts,
                                    "unquote": lambda text: text})


def test_network_failure_keeps_partial_and_other_files(tmp_path: Path):
    """**网络类失败不清半成品**（2026-12-12 用户要求：失败也要能接着下）。

    目录里别人的文件更是一个字节都不许动（老约定不变）。
    """
    keep = tmp_path / "1820618"
    keep.write_bytes(b"previous-download")

    def _raise(*_args, **_kwargs):
        raise OSError("timed out")

    ports = _download_ports(
        {"transfer": _raise, "policy": lambda: "auto"},
        {"discard_partial": lambda target, log=None: ["1820618.mcdownload"]},
    )
    path, message, slow = uc_download.download(
        ports, "https://gamebanana.com/dl/1820618", tmp_path)
    assert path is None
    assert "timed out" in message
    assert slow is True, "超时归到网太慢，否则前端弹不出开 VPN 的提示"
    assert not ports.calls.get(("paths", "discard_partial")), "网络断线要留着断点"
    assert keep.read_bytes() == b"previous-download", "目录里已有的文件绝不许动"


def test_content_failure_cleans_partial(tmp_path: Path):
    """**内容类失败**（sha256 不符）才清半成品：留着只会再拿到同一份坏内容。"""
    def _raise(*_args, **_kwargs):
        raise OSError("sha256 校验失败（期望 ab…，实际 cd…），已丢弃下载内容")

    ports = _download_ports(
        {"transfer": _raise, "policy": lambda: "auto"},
        {"discard_partial": lambda target, log=None: ["x.mcdownload"]},
    )
    path, message, _slow = uc_download.download(
        ports, "https://gamebanana.com/dl/1", tmp_path)
    assert path is None
    assert "sha256" in message
    cleaned = ports.calls[("paths", "discard_partial")][0]["args"][0]
    assert Path(cleaned).name == "1", "清理要看准这次的目标：%s" % (cleaned,)


def test_pause_keeps_partial_files(tmp_path: Path):
    """暂停**保留**断点（下次「继续」能续传），判据在**取消那一刻**现读。"""
    state = {"pause": False}

    def _stop(*_args, **_kwargs):
        # 用户是在下载**跑起来之后**才点暂停的：到取消那一刻 pause 才变 True
        state["pause"] = True
        raise Stopped("用户暂停")

    ports = _download_ports(
        {"transfer": _stop, "policy": lambda: "auto"},
        {"discard_partial": lambda target, log=None: []},
    )
    path, message, _slow = uc_download.download(
        ports, "https://example.com/mod.zip", tmp_path, keep_partial=lambda: state["pause"])
    assert path is None
    assert message == uc_download.STOP_PAUSED
    assert not ports.calls.get(("paths", "discard_partial")), "暂停不许清半成品"


def test_terminate_cleans_partial_files(tmp_path: Path):
    """终止**清干净**（同一个入口，只看那一刻的 pause 状态）。"""
    def _stop(*_args, **_kwargs):
        raise Stopped("用户终止")

    ports = _download_ports(
        {"transfer": _stop, "policy": lambda: "auto"},
        {"discard_partial": lambda target, log=None: ["x.mcdownload"]},
    )
    _path, message, _slow = uc_download.download(
        ports, "https://example.com/mod.zip", tmp_path, keep_partial=False)
    assert message == uc_download.STOP_TERMINATED
    assert ports.calls.get(("paths", "discard_partial")), "终止必须清掉半成品"


def test_resolve_policy_never_rewrites_auto_into_always():
    """auto 不许被改写成 always（2026-12-03：32 路 Range 拿回 0 字节那次的根因）。"""
    ports = fake_moddl_ports(transfers={"policy": lambda: "auto"})
    assert uc_download.resolve_policy(ports, None) == "auto"
    assert uc_download.resolve_policy(ports, True) == "auto"
    assert uc_download.resolve_policy(ports, False) == "never"
    never = fake_moddl_ports(transfers={"policy": lambda: "never"})
    assert uc_download.resolve_policy(never, True) == "never"
