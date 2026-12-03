---
uid: 7c41e0a1
id: modecontroller.backend.shell.overlay-host
parent: modecontroller.backend.shell
tags: [panel, overlay, window, hotkey]
name: {zh: "游戏内覆盖层面板", en: "In-Game Overlay Panel"}
description:
  zh: >
      统一面板的外部载体：一个透明置顶窗口（frameless / on_top / transparent / focus=False）+ 全局热键，显隐走 Win32，首次显示后把前台还给游戏；同一模块里给覆盖层挂一个精简 js_api（bootstrap / apply_action / reload / status / close），并把多次 F10 合并成一次。两版都用它，不依赖 ReShade。
      
  en: >
      The external carrier for the unified panel: a transparent top-most window (frameless / on_top / transparent / focus=False) with a global hotkey, shown and hidden through Win32 while handing the foreground back to the game after the first show. The same module exposes a minimal js_api to that window (bootstrap / apply_action / reload / status / close) and coalesces repeated F10 reloads. Both editions use it; no ReShade involved.
      
revision: 866c08825ec9ae9bd57c55fad918d76001f63c6b
updated_at: "2026-12-03T16:11:49.333Z"
fingerprint: f1e661013f8307d066242a0ce33c618cc070cb0ac24ba51fd6337392a0ea6a3b
source:
  - path: "endfieldmodcontroller/overlay_host.py"
    line: 678
    end_line: 1774
  - path: "endfieldmodcontroller/overlay_api.py"
    line: 317
    end_line: 932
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
    to: modecontroller.backend.library.actions
    label: {zh: "动作清单来源", en: "Source of the action manifest"}
---
