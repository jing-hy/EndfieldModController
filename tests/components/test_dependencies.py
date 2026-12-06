# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations
import pytest

import json
import tempfile
import zipfile
from pathlib import Path

from endfieldmodcontroller import core, dependencies


class _Env_DependencyTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-dep-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.library.mkdir(parents=True)
        self.manifest_path = self.root / "dependencies.json"

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _make_zip(self, name: str = "MyDep.zip") -> Path:
        archive = self.root / name
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("MyDep/mod.ini", "[Constants]\nglobal persist $enabled = 1\n")
        return archive


@pytest.fixture()
def env_dependency():
    env = _Env_DependencyTests()
    yield env
    env._teardown()


def test_update_from_url_zip(env_dependency) -> None:
    archive = env_dependency._make_zip()
    spec = dependencies.DependencySpec(
        key="MyDep",
        display="MyDep",
        source="url",
        install_dir="_deps/MyDep",
        url=archive.as_uri(),
    )
    result = dependencies.update_dependency(spec, env_dependency.library)
    assert (result.status == "downloaded")
    assert ((env_dependency.library / "_deps" / "MyDep" / "mod.ini").is_file())
    # second run should see the marker and report up to date
    result2 = dependencies.update_dependency(spec, env_dependency.library)
    assert (result2.status == "up_to_date")


def test_update_all_progress_callback(env_dependency) -> None:
    archive = env_dependency._make_zip()
    spec = dependencies.DependencySpec(
        key="MyDep",
        display="MyDep",
        source="url",
        install_dir="_deps/MyDep",
        url=archive.as_uri(),
    )
    events = []
    results = dependencies.update_all(
        {"MyDep": spec},
        env_dependency.library,
        dry_run=False,
        progress=lambda current, total, key, status: events.append((current, total, key, status)),
    )
    assert (len(results) == 1)
    assert (events)
    assert (events[-1][0] == events[-1][1])
    assert (events[-1][2] == "MyDep")


def test_select_missing_dependencies(env_dependency) -> None:
    spec = dependencies.DependencySpec(
        key="MyDep",
        display="MyDep",
        source="url",
        install_dir="_deps/MyDep",
        url="file:///nonexistent.zip",
    )
    selected = dependencies.select_missing_dependencies({"MyDep": spec}, env_dependency.library, ["MyDep"])
    assert ("MyDep" in selected)
    (env_dependency.library / "_deps" / "MyDep").mkdir(parents=True)
    selected = dependencies.select_missing_dependencies({"MyDep": spec}, env_dependency.library, ["MyDep"])
    assert ("MyDep" not in selected)


def test_manifest_and_report(env_dependency) -> None:
    env_dependency.manifest_path.write_text(json.dumps({
        "MyDep": {
            "display": "MyDep",
            "source": "url",
            "url": "file:///nonexistent.zip",
            "install_dir": "_deps/MyDep",
        }
    }), encoding="utf-8")
    manifest = dependencies.load_manifest(env_dependency.manifest_path)
    assert ("MyDep" in manifest)
    mod = core.ModInfo(
        id="m1", name="夏日", path=env_dependency.library / "夏日", kind="character",
        conflict_group="陈", requires=["MyDep"],
    )
    report = dependencies.dependency_report(env_dependency.library, [mod], env_dependency.manifest_path)
    assert (report["required"] == ["MyDep"])
    assert (not report["manifest"]["MyDep"]["present"])
