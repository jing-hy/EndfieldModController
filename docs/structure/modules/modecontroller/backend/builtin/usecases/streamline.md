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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 9157d22ae190805f67c1e20331092ccdc77ecb23a47ab73d06fda75293f45f1e
source:
  - path: "endfieldmodcontroller/usecases/builtin/streamline.py"
    line: 1
    end_line: 250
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
