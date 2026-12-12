# SPDX-License-Identifier: AGPL-3.0-only
"""测试用的假端口（fake ports）—— 让领域层的测试**不碰真实实现**。

为什么要有它（`CONTRIBUTING.md` §二「测试规范」第 5 条）：

用例层（`usecases/`）的函数签名都是 `f(ports: Ports, config, ...)`，端口由组合根注入。
以前的测试习惯是「monkeypatch `crash.*` / `launch.*` 的真实现，再调门面」—— 那是**测接口层**，
而且一旦实现改名就整片变红。现在统一在这里造一组桩：

    from support.fakes import fake_crash_ports
    from endfieldmodcontroller.usecases.crash import advice as uc_advice

    ports = fake_crash_ports(evidence={"gpu_driver_vulkan_crash": lambda cfg: "命中 nvoglv64"})
    advice = uc_advice.crash_advice(ports, config, {})

* 桩的默认返回值是 `None`；`list` / `dict` / `bool` 这类**注解可推导**的返回类型会按注解给
  `[]` / `{}` / `False`（少一次 `AttributeError`，也少一次"忘了覆盖"的假绿）；
* 覆盖用关键字传：键是**方法名**，值是该方法的实现；
* 每个桩都记调用（`ports.calls`），断言"叫了什么"比断言"真实现被 monkeypatch"更稳。

接口层的测试仍然 monkeypatch —— 那是它的职责；这里只服务领域层。
"""
from __future__ import annotations

import typing
from typing import Any, Callable

from endfieldmodcontroller.usecases import ports as launch_ports
from endfieldmodcontroller.usecases.appupdate import ports as appupdate_ports
from endfieldmodcontroller.usecases.componentupdate import ports as componentupdate_ports
from endfieldmodcontroller.usecases.crash import ports as crash_ports
from endfieldmodcontroller.usecases.deps import ports as deps_ports
from endfieldmodcontroller.usecases.diag import ports as diag_ports
from endfieldmodcontroller.usecases.dlss5 import ports as dlss5_ports
from endfieldmodcontroller.usecases.moddl import ports as moddl_ports
from endfieldmodcontroller.usecases.reshade import ports as reshade_ports
from endfieldmodcontroller.usecases.sbm import ports as sbm_ports
from endfieldmodcontroller.usecases.store import ports as store_ports


def _default_for(annotation: Any) -> Any:
    """按返回注解给一个"形状正确"的默认值：list/dict/set/tuple/bool/str/Path/None。"""
    origin = typing.get_origin(annotation)
    if origin in (list,):
        return []
    if origin in (dict,):
        return {}
    if origin in (set,):
        return set()
    if origin in (tuple,):
        return ()
    if annotation in (bool,):
        return False
    if annotation in (int, float):
        return 0
    if annotation in (str,):
        return ""
    return None


def _protocol_methods(protocol: type) -> dict[str, Any]:
    """协议里的公开方法 → 返回注解（没有注解的记 None）。

    ⚠️ `ports.py` 用了 `from __future__ import annotations`，方法注解是**字符串**，
    所以必须走 `typing.get_type_hints` 解析，不能直接看 `__annotations__`。
    """
    found: dict[str, Any] = {}
    for name, value in vars(protocol).items():
        if name.startswith("_"):
            continue
        if not callable(value):
            continue
        try:
            found[name] = typing.get_type_hints(value).get("return")
        except Exception:  # noqa: BLE001 —— 解析不了就当没有注解
            found[name] = None
    return found


class _Recorder:
    """记录桩调用：`ports.calls[("evidence", "gpu_driver_vulkan_crash")] = [...]`。"""

    def __init__(self) -> None:
        self.calls: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def note(self, group: str, method: str, args: tuple, kwargs: dict) -> None:
        self.calls.setdefault((group, method), []).append({"args": args, "kwargs": kwargs})

    def called(self, group: str, method: str) -> bool:
        return (group, method) in self.calls


def _make_port(protocol: type, overrides: dict[str, Callable[..., Any]], group: str,
               recorder: _Recorder) -> Any:
    """按协议造一个桩对象：未覆盖的方法返回按注解推导的默认值，并记录调用。"""
    methods = _protocol_methods(protocol)
    unknown = set(overrides) - set(methods)
    if unknown:
        raise AssertionError(f"{protocol.__name__} 没有这些方法：{sorted(unknown)}")
    attributes: dict[str, Any] = {}
    for name, annotation in methods.items():
        override = overrides.get(name)

        def stub(*args: Any, __name=name, __override=override, __default=_default_for(annotation),
                 **kwargs: Any) -> Any:
            recorder.note(group, __name, args, kwargs)
            if __override is not None:
                return __override(*args, **kwargs)
            return __default

        attributes[name] = staticmethod(stub)   # 不绑定 self：端口方法的第一个参数就是 config
    return type("Fake" + protocol.__name__, (), attributes)()


def _make_ports(container: type, prefix: str, recorder: _Recorder,
                **overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """按 Ports 协议容器造一组端口；`overrides_by_group` 的键是端口属性名。"""
    hints = typing.get_type_hints(container)
    unknown = set(overrides_by_group) - set(hints)
    if unknown:
        raise AssertionError(f"{container.__name__} 没有这些端口：{sorted(unknown)}")
    attributes: dict[str, Any] = {}
    for prop, protocol in hints.items():
        attributes[prop] = _make_port(protocol, overrides_by_group.get(prop, {}), prop, recorder)
    ports = type("Fake" + prefix + "Ports", (), attributes)()
    ports.calls = recorder.calls          # {(端口, 方法): [{"args":..., "kwargs":...}]}
    ports.recorder = recorder
    return ports


def fake_appupdate_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """程序自更新的一整组假端口（7 个端口，见 `usecases/appupdate/ports.py`）。

    用法：`fake_appupdate_ports(observe={"is_lite": lambda: True},
    files={"read_cache": lambda cfg: {"latest": "9.9.9"}})`
    —— "按通道隔离缓存 / 只读窥视不联网 / 载荷过期 / 装过没生效"这些判断可以直接测，
    不必真联网、也不必碰真实 runtime。
    """
    return _make_ports(appupdate_ports.Ports, "AppUpdate", _Recorder(), **overrides_by_group)


def fake_componentupdate_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """组件更新的一整组假端口（7 个端口，见 `usecases/componentupdate/ports.py`）。

    用法：`fake_componentupdate_ports(versions={"sbm_local_version": lambda cfg: "2.3.5"})`
    —— "没装就装上""已是最新就不下"这类四态判断可以直接测，不必碰真实磁盘或联网。
    """
    return _make_ports(componentupdate_ports.Ports, "ComponentUpdate", _Recorder(),
                       **overrides_by_group)


def fake_crash_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """崩溃取证的一整组假端口（9 个端口，见 `usecases/crash/ports.py`）。

    用法：`fake_crash_ports(evidence={"gpu_driver_vulkan_crash": lambda cfg: ""})`
    """
    return _make_ports(crash_ports.Ports, "Crash", _Recorder(), **overrides_by_group)


def fake_launch_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """一键启动的一整组假端口（5 个端口，见 `usecases/ports.py`）。"""
    return _make_ports(launch_ports.Ports, "Launch", _Recorder(), **overrides_by_group)


def fake_dlss5_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """DLSS5 组件的一整组假端口（7 个端口，见 `usecases/dlss5/ports.py`）。"""
    return _make_ports(dlss5_ports.Ports, "Dlss5", _Recorder(), **overrides_by_group)


def fake_reshade_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """ReShade 部署与探测的一整组假端口（4 个端口，见 `usecases/reshade/ports.py`）。

    用法：`fake_reshade_ports(environment={"is_lite": lambda: True})` ——
    这样"轻量版不注入底座"这类判断可以直接测，不必碰真实磁盘或 edition 全局态。
    """
    return _make_ports(reshade_ports.Ports, "Reshade", _Recorder(), **overrides_by_group)


def fake_store_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """Mod 商城的一整组假端口（5 个端口，见 `usecases/store/ports.py`）。

    用法：`fake_store_ports(http={"get": lambda path, params, **kw: {"_aRecords": []}})`
    —— "翻页重试 / 残缺合并 / 分类缓存回退"这些判断可以直接测，不必真联网或真落盘。
    """
    return _make_ports(store_ports.Ports, "Store", _Recorder(), **overrides_by_group)


def fake_deps_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """依赖清单与下载的一整组假端口（3 个端口，见 `usecases/deps/ports.py`）。

    用法：`fake_deps_ports(files={"read_manifest_json": lambda path: {...}})`
    —— "清单外还有哪些没声明""按依赖名挑缺失项""批量先全跑再重试"这些判断
    可以直接测，不必联网、不碰真实 Mod 库。
    """
    return _make_ports(deps_ports.Ports, "Deps", _Recorder(), **overrides_by_group)


def fake_moddl_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """Mod 下载的一整组假端口（7 个端口，见 `usecases/moddl/ports.py`）。

    用法：`fake_moddl_ports(naming={"url_parts": lambda url: ("https", "h", "/x.zip")})`
    —— "只收 http/https""无后缀直链按内容补后缀""下载失败清续传产物"这些判断可以直接测，
    既不联网、也不碰真实磁盘。
    """
    return _make_ports(moddl_ports.Ports, "Moddl", _Recorder(), **overrides_by_group)


def fake_diag_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """诊断域的一整组假端口（6 个端口，见 `usecases/diag/ports.py`）。

    用法：`fake_diag_ports(processes={"exit_code": lambda handle: 3221225781})`
    —— "进程消失时也要给出退出码""拿不到句柄才降级"这类判据可以直接测，
    既不必真开句柄，也不会在本机跑 tasklist / PowerShell。
    """
    return _make_ports(diag_ports.Ports, "Diag", _Recorder(), **overrides_by_group)


def fake_sbm_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """乳摇（SecondaryMotion）的一整组假端口（9 个端口，见 `usecases/sbm/ports.py`）。

    用法：`fake_sbm_ports(inject={"inject_dll": lambda pid, dll: ...})`
    —— "等 IL2CPP、已有就跳过、失败只记不抛"这些顺序与判断可以直接测，不必真碰进程。
    """
    return _make_ports(sbm_ports.Ports, "Sbm", _Recorder(), **overrides_by_group)


__all__ = ["fake_appupdate_ports", "fake_componentupdate_ports", "fake_crash_ports",
           "fake_deps_ports", "fake_diag_ports", "fake_dlss5_ports", "fake_launch_ports",
           "fake_moddl_ports", "fake_reshade_ports", "fake_sbm_ports", "fake_store_ports"]
