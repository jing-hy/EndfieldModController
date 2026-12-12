---
uid: 7c41e0a1
id: modecontroller.backend.overlay.facade
parent: modecontroller.backend.overlay
tags: [panel, overlay, window, hotkey, gate]
name: {zh: "游戏内覆盖层面板", en: "In-Game Overlay Panel"}
description:
  zh: >
      覆盖层唯一的对外面：构造出覆盖层服务（create_service）并 re-export 宿主、门禁、几何、热键、外观等既有公开名——拆包前从这里取的那些符号一个不少。入口文件只经它拿服务并调 start / shutdown / status。
      
  en: >
      The single public face of the overlay: builds the overlay service (create_service) and re-exports the previously public names (host, gate, geometry, hotkey, style). The entry module only takes the service here and calls start / shutdown / status.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.674Z"
fingerprint: 90ab064152701f38a2061471516f20814709a55dccf82b80614115084705705e
source:
  - path: "endfieldmodcontroller/overlay_host.py"
    line: 1
    end_line: 182
apis:
  - protocol: rpc
    path: "overlay_host.create_service"
    description:
      zh: >
          构造覆盖层服务：入口文件拿它并调 start / shutdown / status。
          
      en: >
          Builds the overlay service; the entry module calls start / shutdown / status on it.
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.adapters
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.service
    label: {zh: "编排生命周期", en: "Owns lifecycle sequencing"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.host
    label: {zh: "窗口状态机", en: "Window state machine"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.gate
    label: {zh: "显隐门禁", en: "Show gate"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.geometry
    label: {zh: "贴边计算", en: "Docking geometry"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.hotkey
    label: {zh: "热键解析", en: "Hotkey parsing"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.style
    label: {zh: "外观换算", en: "Appearance math"}
  - kind: call
    to: modecontroller.backend.overlay.overlay-api
    label: {zh: "对外接口", en: "Public API"}
---
