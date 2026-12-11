---
uid: 7c41e0a1
id: modecontroller.backend.shell.overlay-host
parent: modecontroller.backend.shell
tags: [panel, overlay, window, hotkey, gate]
name: {zh: "游戏内覆盖层面板", en: "In-Game Overlay Panel"}
description:
  zh: >
      统一面板的外部载体：一个半透明、圆角、不进任务栏的置顶窗口（frameless / on_top / transparent / focus=False；Win32 层用 LWA_ALPHA 压整窗透明度、SetWindowRgn 裁圆角，整块面板都能拖走），全局热键显隐，首次显示后把前台还给游戏。创建有门禁：只有本次从管理器启动、且进程里真注入了 EFMI 的 d3d11.dll 才建窗（evaluate_overlay_gate + injected_in_process）。同一模块给覆盖层挂精简 js_api，并把多次 F10 合并成一次。
      
  en: >
      The external carrier for the unified panel: a translucent, rounded, top-most window kept out of the taskbar (LWA_ALPHA sets opacity, SetWindowRgn rounds corners; the whole panel drags), a global hotkey, foreground returned after the first show. Creation is gated: only when launched by the manager and EFMI's d3d11.dll is truly injected. Also exposes a minimal js_api (bootstrap / apply_action / reload / status / close) and coalesces F10 reloads.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.356Z"
fingerprint: 7c02e8d233c1448e79cf78bd169b91b1bc42d78976c9f5eba0f11190084a7f7a
source:
  - path: "endfieldmodcontroller/overlay_host.py"
    line: 1
    end_line: 924
  - path: "endfieldmodcontroller/overlay_api.py"
    line: 212
    end_line: 224
  - path: "endfieldmodcontroller/overlay_api.py"
    line: 226
    end_line: 261
  - path: "endfieldmodcontroller/overlay_api.py"
    line: 274
    end_line: 308
apis:
  - protocol: rpc
    path: "OverlayApi.bootstrap"
    description:
      zh: >
          首屏：分组动作 + 当前档位 + 环境状态。
          
      en: >
          First paint: grouped actions, current options and environment status.
          
  - protocol: rpc
    path: "OverlayApi.apply_action"
    description:
      zh: >
          切一档（写持久变量）并按需排队一次 F10。
          
      en: >
          Advance one option (writes the persisted variable) and queue at most one F10.
          
  - protocol: rpc
    path: "OverlayApi.status"
    description:
      zh: >
          游戏是否在跑、动作清单是否就绪、重载是否在进行。
          
      en: >
          Game running, manifest ready, reload in flight.
          
deps:
  - kind: call
    to: modecontroller.backend.library.panel-model
    label: {zh: "读动作、算下一档", en: "Reads and advances actions"}
  - kind: call
    to: modecontroller.backend.library.usecases.actions
    label: {zh: "动作清单来源", en: "Source of the action manifest"}
  - kind: call
    to: modecontroller.backend.observe.sample
    label: {zh: "调用其函数", en: "Calls its functions"}
---
