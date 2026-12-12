---
uid: f30491ea
id: modecontroller.backend.overlay.usecases.geometry
parent: modecontroller.backend.overlay.usecases
tags: [overlay, geometry]
name: {zh: "贴边与边界计算", en: "Docking Geometry"}
description:
  zh: >
      把面板贴到显示器工作区右侧并算出位置与尺寸；坐标钳在虚拟屏幕内，算飞了用户看到的就是“一拖就没了”。
      
  en: >
      把面板贴到显示器工作区右侧并算出位置与尺寸；坐标钳在虚拟屏幕内，算飞了用户看到的就是“一拖就没了”。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.564Z"
fingerprint: 4304c287b05949c5ad04e7ffde6aaf9b116211df3ae20f858affdd94506dc503
source:
  - path: "endfieldmodcontroller/usecases/overlay/geometry.py"
apis:
  - protocol: rpc
    path: "overlay.geometry.compute_bounds"
    description:
      zh: >
          贴工作区右侧算边界
          
      en: >
          Dock bounds on the work area
          
  - protocol: rpc
    path: "overlay.geometry.clamp_drag"
    description:
      zh: >
          拖动坐标钳进屏幕
          
      en: >
          Clamp drag coordinates on screen
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.usecases.style
    label: {zh: "调用", en: "Calls"}
---
