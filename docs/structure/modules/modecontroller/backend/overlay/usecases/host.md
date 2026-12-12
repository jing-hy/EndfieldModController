---
uid: ca2dfd8d
id: modecontroller.backend.overlay.usecases.host
parent: modecontroller.backend.overlay.usecases
tags: [overlay, host]
name: {zh: "宿主状态机", en: "Host State Machine"}
description:
  zh: >
      窗口宿主的显隐与拖动状态机：绑定迟到的窗口、首次显示后把前台还给游戏、拖动时钳住坐标、记住用户拖到的位置。只通过端口动窗口。
      
  en: >
      窗口宿主的显隐与拖动状态机：绑定迟到的窗口、首次显示后把前台还给游戏、拖动时钳住坐标、记住用户拖到的位置。只通过端口动窗口。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.564Z"
fingerprint: 970b378188619b14637c67bb108ac1162914464530e15e969885965208588910
source:
  - path: "endfieldmodcontroller/usecases/overlay/host.py"
apis:
  - protocol: rpc
    path: "overlay.host.OverlayHost.show"
    description:
      zh: >
          显示面板并置顶不抢焦点
          
      en: >
          Show the panel on top without stealing focus
          
  - protocol: rpc
    path: "overlay.host.OverlayHost.drag_move"
    description:
      zh: >
          开始一次拖动
          
      en: >
          Start one drag
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.usecases.geometry
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.hotkey
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.usecases.style
    label: {zh: "调用", en: "Calls"}
---
