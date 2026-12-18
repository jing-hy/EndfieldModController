# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations
import pytest

import tempfile
import pathlib
import zipfile
from pathlib import Path

from endfieldmodcontroller import dependencies, runtime_deps
from endfieldmodcontroller.builtin import archives as builtin_archives
from endfieldmodcontroller.builtin import upstream as builtin_upstream
from endfieldmodcontroller.config import AppConfig


class _Env_RuntimeDepsTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-builtin-")
        self.root = Path(self.tmp.name)
        self.xxmi_zip = self.root / "xxmi.zip"
        self.xxmi_libs_zip = self.root / "xxmi-libs.zip"
        self.efmi_zip = self.root / "efmi.zip"
        self.manifest_json = self.root / "Manifest.json"
        with zipfile.ZipFile(self.xxmi_zip, "w") as zf:
            zf.writestr("XXMI/Resources/Bin/XXMI Launcher.exe", b"exe")
        with zipfile.ZipFile(self.xxmi_libs_zip, "w") as zf:
            zf.writestr("d3d11.dll", b"dll")
        with zipfile.ZipFile(self.efmi_zip, "w") as zf:
            zf.writestr("EFMI/Core/EFMI/main.ini", b"ini")
        # Endfield Poser（第四方插件，2026-10-01 起也在 ensure_all 的批次里）
        self.poser_zip = self.root / "poser.zip"
        with zipfile.ZipFile(self.poser_zip, "w") as zf:
            zf.writestr("plugin/poser.dll", b"dll")
        self.eff_zip = self.root / "eff.zip"
        with zipfile.ZipFile(self.eff_zip, "w") as zf:
            zf.writestr("d3dcompiler_47.dll", b"proxy")
            zf.writestr("plugin/eff.dll", b"dll")
        self.manifest_json.write_text('{"version": "v-test", "signatures": {}}', encoding="utf-8")
        self.config_path = self.root / "config.json"
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            # 内置那份（绝对写法）—— 用户填了外部路径时 ensure_efmi 不该覆盖，
            # 那一半由 test_external_xxmi_is_not_hijacked 覆盖。
            staging_mods_dir=str(self.root / "runtime" / "builtin" / "XXMI" / "EFMI" / "Mods"),
            builtin_runtime_dir=str(self.root / "runtime" / "builtin"),
            dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
        )
        self.config._config_path = str(self.config_path)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _make_external_xxmi(self) -> Path:
        """造一份「用户自己那份 XXMI」（带 `EFMI\\d3d11.dll`，供 _external_efmi_mods 识别）。"""
        external = self.root / "my-xxmi"
        (external / "Resources" / "Bin").mkdir(parents=True, exist_ok=True)
        (external / "Resources" / "Bin" / "XXMI Launcher.exe").write_bytes(b"exe")
        (external / "EFMI").mkdir(parents=True, exist_ok=True)
        (external / "EFMI" / "d3d11.dll").write_bytes(b"dll")
        return external


@pytest.fixture()
def env_runtime_deps():
    env = _Env_RuntimeDepsTests()
    yield env
    env._teardown()


def test_ensure_builtin_runtime(env_runtime_deps) -> None:
    def fake_latest(repo, pattern, **kwargs):
        # 签名与 builtin_upstream.latest_release_asset 一致：第 4 项是 Release 资产的 sha256 digest。
        # 2026-10-01 起多了 include_prerelease 关键字（Poser 上游只发预发布版，必须用它）。
        if repo == runtime_deps.XXMI_REPO:
            return env_runtime_deps.xxmi_zip.as_uri(), "v-test", "xxmi.zip", ""
        if repo == runtime_deps.POSER_REPO:
            return env_runtime_deps.poser_zip.as_uri(), "v-test", "poser.zip", ""
        if repo == runtime_deps.EFF_REPO:
            return env_runtime_deps.eff_zip.as_uri(), "v-test", "eff.zip", ""
        return env_runtime_deps.efmi_zip.as_uri(), "v-test", "efmi.zip", ""

    # ⚠️ 用 `**kwargs` 接住新参数：`_download_extract` 之后又加了 `log`（把 fastnet
    # 的换线路信息写进日志，2026-10-03），写死形参会让"只改产品不改测试"直接 TypeError。
    def fake_extract(url, asset_name, target, byte_progress=None, index=1, total=1,
                     key="builtin", expected_sha256="", **kwargs):
        mapping = {
            "xxmi.zip": env_runtime_deps.xxmi_zip,
            "XXMI-PACKAGE-v-test.zip": env_runtime_deps.xxmi_libs_zip,
            "efmi.zip": env_runtime_deps.efmi_zip,
            "eff.zip": env_runtime_deps.eff_zip,
            "poser.zip": env_runtime_deps.poser_zip,
        }
        dependencies.extract_archive(mapping[asset_name], target, strip_root=True)

    def fake_release_info(repo):
        return {
            "tag_name": "v-test",
            "assets": [
                {"name": "XXMI-PACKAGE-v-test.zip", "browser_download_url": "local:xxmi-libs"},
                {"name": "Manifest.json", "browser_download_url": env_runtime_deps.manifest_json.as_uri()},
            ],
        }

    def fake_asset_url(release, name):
        for asset in release["assets"]:
            if asset["name"] == name:
                return asset["browser_download_url"]
        raise AssertionError(name)

    original_latest = builtin_upstream.latest_release_asset
    original_extract = builtin_archives.install_archive
    original_release = builtin_upstream.release_info
    original_asset = builtin_upstream.asset_url
    # ★ Streamline（2026-10-06 加）：它**不走** `_latest_release_asset`（那会被
    #   `max(asset_sort_key)` 选到 aarch64 那份），而是自己挑资产 ⇒ 单独打桩，
    #   否则测试会去连真实 GitHub。
    original_streamline = builtin_upstream.streamline_asset
    builtin_upstream.streamline_asset = lambda: (
        (env_runtime_deps.xxmi_zip.parent / "streamline-fake.zip").as_uri(), "v-test", "efmi.zip", "")
    # 造"本地已就位" ⇒ _skip_online_check 直接返回"已是最新"，一次网络都不发
    streamline_dir = pathlib.Path(env_runtime_deps.config.runtime_path) / "streamline"
    streamline_dir.mkdir(parents=True, exist_ok=True)
    (streamline_dir / "nvngx_dlssg.dll").write_bytes(b"fake")
    builtin_upstream.latest_release_asset = fake_latest
    builtin_archives.install_archive = fake_extract
    builtin_upstream.release_info = fake_release_info
    builtin_upstream.asset_url = fake_asset_url
    try:
        # ★ `force=True`：这是「用户在依赖页亲手点了下载」的语义（2026-11-28 起）。
        #   一键启动那条路（`force=False`）遇到"本地没有"**只报告、不下载**，
        #   由 test_missing_components_are_reported_not_downloaded 钉住。
        results = runtime_deps.ensure_all(env_runtime_deps.config, force=True)
    finally:
        builtin_upstream.latest_release_asset = original_latest
        builtin_archives.install_archive = original_extract
        builtin_upstream.release_info = original_release
        builtin_upstream.asset_url = original_asset
        builtin_upstream.streamline_asset = original_streamline
    # ⚠️ 2026-10-05 起：`ensure_all` 末尾会**追加一条 VC++ 运行库检查** —— 它**不是我们的
    # 组件**（不是解压包，得跑微软官方安装器），所以不进 `steps`，只在结果里报"要不要装"。
    # ★ 2026-10-06：`steps` 里多了 **Streamline**（多帧生成 6x 用的运行库，用户要求
    #   "把下载接进依赖列表"）⇒ 前五项是组件、最后一项才是环境检查。
    keys = [r.key for r in results]
    assert (keys[:6] == ["XXMI", "XXMI-Libs", "EFMI", "EFF", "Poser", "Streamline"])
    assert (keys[6:] == ["VC++ 运行库"]), "VC++ 运行库那条检查必须还在（前端靠它弹窗）"
    assert (env_runtime_deps.config.xxmi_launcher.endswith("XXMI Launcher.exe"))
    efmi_root = env_runtime_deps.config.builtin_runtime_path / "XXMI" / "EFMI"
    assert ((efmi_root / "Core" / "EFMI" / "main.ini").is_file())
    assert (env_runtime_deps.config.staging_mods_path == efmi_root / "Mods")
    report = runtime_deps.builtin_report(env_runtime_deps.config)
    assert (report["XXMI"]["present"])
    assert (report["XXMI-Libs"]["present"])
    assert (report["EFMI"]["present"])
    assert (report["EFF"]["present"])
    # Poser：安装包下到 runtime\poser 之后 present 必须为真（供依赖页显示）
    assert (report["Poser"]["present"])


def test_external_xxmi_is_not_hijacked(env_runtime_deps) -> None:
    """用户指定自己那份 XXMI 时，自动流程不许改他的路径（2026-09-30 issue #4）。"""
    external = env_runtime_deps._make_external_xxmi()
    launcher = str(external / "Resources" / "Bin" / "XXMI Launcher.exe")
    env_runtime_deps.config.xxmi_launcher = launcher
    env_runtime_deps.config.staging_mods_dir = str(external / "EFMI" / "Mods")

    assert (not runtime_deps._points_at_builtin(env_runtime_deps.config, launcher))
    assert (not runtime_deps._points_at_builtin(env_runtime_deps.config, env_runtime_deps.config.staging_mods_dir))
    assert (runtime_deps._points_at_builtin(env_runtime_deps.config, ""))
    assert (runtime_deps._points_at_builtin(
                env_runtime_deps.config, str(env_runtime_deps.config.builtin_runtime_path / "XXMI" / "EFMI" / "Mods")))

    env_runtime_deps.config.autofill(deep=False)
    assert (env_runtime_deps.config.xxmi_launcher == launcher)
    assert (env_runtime_deps.config.staging_mods_dir == str(external / "EFMI" / "Mods"))


def test_staging_follows_external_xxmi(env_runtime_deps) -> None:
    """用了外部 XXMI、但 staging 还是内置默认值时，自动跟到那份的 `EFMI\\Mods`。"""
    external = env_runtime_deps._make_external_xxmi()
    env_runtime_deps.config.xxmi_launcher = str(external / "Resources" / "Bin" / "XXMI Launcher.exe")
    env_runtime_deps.config.staging_mods_dir = str(env_runtime_deps.config.builtin_runtime_path / "XXMI" / "EFMI" / "Mods")

    filled = env_runtime_deps.config.autofill(deep=False)
    assert ("staging_mods_dir" in filled)
    got = Path(env_runtime_deps.config.staging_mods_dir)
    # 同一个目录在 Windows 下可能是长名/短名（ADMINI~1）、大小写也不同，比对结构
    assert ((got.name, got.parent.name, got.parent.parent.name) == ("Mods", "EFMI", "my-xxmi"))


def test_missing_components_are_reported_not_downloaded(env_runtime_deps) -> None:
    """缺内置组件时**启动流程一条网络都不许发**（2026-11-28 用户现场）。

        原话：「一键启动要是要安装应该调到下载安装，而不是卡在那」—— 他看到的是「正在启动…」
        十几分钟不动，日志里是后端自己在下 58 MB 的 XXMI、接着又去查 XXMI-Libs 的上游。
        现在这条路径（`force=False`）只报 `update_available`，下载归「下载」页（`force=True`）。
        """
    original_latest = builtin_upstream.latest_release_asset
    original_extract = builtin_archives.install_archive
    original_release = builtin_upstream.release_info

    def boom(*args, **kwargs):
        raise AssertionError("启动流程不该联网 / 下载")

    builtin_upstream.latest_release_asset = boom
    builtin_archives.install_archive = boom
    builtin_upstream.release_info = boom
    # ⚠️ **必须一起打桩**（2026-11-28 实测）：`ensure_streamline` 在 force=False 时仍会读
    #   宿主机的 `Player.log` 判断"Streamline manifest 是否坏"，一旦命中就把 force 改成 True
    #   并真的去下 263 MB 的 SDK —— 在开发机上这条测试因此要跑 **59~97 秒**（全是 SSL 下载）。
    #   "启动流程不该联网" 这条断言不该依赖宿主机日志内容。
    from endfieldmodcontroller import crashwatch

    original_broken = crashwatch.streamline_manifest_broken
    crashwatch.streamline_manifest_broken = lambda cfg: ""
    try:
        results = runtime_deps.ensure_all(env_runtime_deps.config)
    finally:
        builtin_upstream.latest_release_asset = original_latest
        builtin_archives.install_archive = original_extract
        builtin_upstream.release_info = original_release
        crashwatch.streamline_manifest_broken = original_broken

    by_key = {r.key: r for r in results}
    for key in ("XXMI", "XXMI-Libs", "EFMI"):
        assert (by_key[key].status == "update_available"), key
        assert ("下载" in by_key[key].message)
    # 本地那份也确实没被"装出来"（否则上面那句只是嘴上说没下）
    assert (not (env_runtime_deps.config.builtin_runtime_path / "XXMI" / "EFMI" / "Core" / "EFMI" / "main.ini").is_file())