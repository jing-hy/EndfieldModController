---
uid: 3f7c1a9e
id: modecontroller.backend.launch.bootstrap
parent: modecontroller.backend.launch
tags: [launch, usecases]
name: {zh: "启动编排（用例）", en: "Launch Orchestration (Use Case)"}
description:
  zh: >
      一键启动的唯一顺序：检查 → 净化 → 铺注入 → 拉起 XXMI → 起监视；另含可单测的纯判断（环境变量、缺内置组件要不要拦、缺系统模块怎么报、提权文案）。只经端口做事，不碰 OS。
      
  en: >
      The single launch sequence plus testable pure decisions; reaches the outside only through declared ports.
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.863Z"
fingerprint: 6fcb12104b8e2b6701f91838341df677901cfc428c7e1749aca75ee6a5c77f4c
source:
  - path: "endfieldmodcontroller/usecases/bootstrap.py"
    line: 1
    end_line: 578
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.ports
    label: {zh: "经端口调接口层", en: "Calls ports"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "读配置模型", en: "Reads the config model"}
---

启动编排本体。

顺序只写这一个文件；`launch/sequence.py` 只是把端口注入进来的组合根。
