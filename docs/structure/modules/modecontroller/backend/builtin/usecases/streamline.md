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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.619Z"
fingerprint: 893bcb5e7800e45925cd22cde14c9023113d6c71301c78d7fba44716ddd864a6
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
