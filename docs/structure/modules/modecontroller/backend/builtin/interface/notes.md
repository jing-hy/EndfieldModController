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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.495Z"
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
