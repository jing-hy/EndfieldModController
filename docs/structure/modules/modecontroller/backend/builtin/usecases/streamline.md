---
uid: cf18e443
id: modecontroller.backend.builtin.usecases.streamline
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "Streamline 运行库", en: "Streamline Libraries"}
description:
  zh: >
      下载 SDK 但**只取 bin\x64 那九个 dll**（不落地 263 MB 全套），再写进游戏目录（先备份、可还原）。
      
  en: >
      下载 SDK 但**只取 bin\x64 那九个 dll**（不落地 263 MB 全套），再写进游戏目录（先备份、可还原）。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.497Z"
fingerprint: 555813ed4637aabb535c245ce4cc24150459ece45edd17f55abb1027d9538629
source:
  - path: "endfieldmodcontroller/usecases/builtin/streamline.py"
apis:
  - protocol: rpc
    path: "builtin.streamline.ensure"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.streamline.deploy"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.usecases.catalog
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.plan
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
