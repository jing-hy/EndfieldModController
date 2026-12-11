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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.502Z"
fingerprint: 67bc7ac8c3e2bd63f344d25bc0f39b3b41ce053d1dcd9c9fbdfc86b8d954dabe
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
