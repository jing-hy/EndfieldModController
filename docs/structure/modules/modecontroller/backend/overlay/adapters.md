---
uid: 885d4774
id: modecontroller.backend.overlay.adapters
parent: modecontroller.backend.overlay
tags: [overlay, ports]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把宿主与面板声明的每个端口方法逐个薄转发到接口层与既有门面（热重载、启动器、Mod 库），零判断；两个组合根分别给出宿主与面板的完整端口集。
      
  en: >
      把宿主与面板声明的每个端口方法逐个薄转发到接口层与既有门面（热重载、启动器、Mod 库），零判断；两个组合根分别给出宿主与面板的完整端口集。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.370Z"
fingerprint: 6c700f577ccbc61775e89c4978db09a68efcfd3d87f4594a7115a3cd40311ee5
source:
  - path: "endfieldmodcontroller/adapters/overlay_ports.py"
apis:
  - protocol: rpc
    path: "overlay.adapters.build_host_ports"
    description:
      zh: >
          宿主端口组合根
          
      en: >
          Host port composition root
          
  - protocol: rpc
    path: "overlay.adapters.build_panel_ports"
    description:
      zh: >
          面板端口组合根
          
      en: >
          Panel port composition root
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.interface.win32
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.interface.screen
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.interface.window
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.interface.hotkey
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.interface.html
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.interface.process
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
---
