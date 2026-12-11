---
uid: e0de4700
id: modecontroller.backend.builtin.interface.notes
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "依赖页日志", en: "Dependency Log"}
description:
  zh: >
      把关键节点写进 `runtime/logs/launch.log`（依赖页的日志框读的就是它）。
      
  en: >
      把关键节点写进 `runtime/logs/launch.log`（依赖页的日志框读的就是它）。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.320Z"
fingerprint: e1240d8103ae38101bf03fb7ce6867454db55cb1b67b66285af0dfaa43c3e170
source:
  - path: "endfieldmodcontroller/builtin/notes.py"
apis:
  - protocol: rpc
    path: "builtin.notes.append"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
