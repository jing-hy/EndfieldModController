---
uid: 948bbfa0
id: modecontroller.backend.overlay.panel.api
parent: modecontroller.backend.overlay.panel
tags: [panel, api]
name: {zh: "面板接口实现", en: "Panel API Implementation"}
description:
  zh: >
      覆盖层 js_api 的实现体：首屏数据、切档、重载、状态行、拖动、首次说明、重扫、收起。失败只落成面板内一行提示，绝不弹系统框（会穿透游戏画面）。
      
  en: >
      覆盖层 js_api 的实现体：首屏数据、切档、重载、状态行、拖动、首次说明、重扫、收起。失败只落成面板内一行提示，绝不弹系统框（会穿透游戏画面）。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.805Z"
fingerprint: 74ad855be3f29bf02a6bc41277a3ba2c2f0756d53f4fc7f35507364c23317e88
source:
  - path: "endfieldmodcontroller/usecases/panel/api.py"
apis:
  - protocol: rpc
    path: "panel.api.apply_action"
    description:
      zh: >
          面板切一档
          
      en: >
          Advance from the panel
          
  - protocol: rpc
    path: "panel.api.bootstrap"
    description:
      zh: >
          面板首屏数据
          
      en: >
          Panel first paint
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.apply
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.reload
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.state
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.throttle
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.views
    label: {zh: "调用", en: "Calls"}
---
