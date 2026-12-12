---
uid: 4f8312e1
id: modecontroller.backend.api.usecases.index-tasks
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "商城索引任务", en: "Store Index Tasks"}
description:
  zh: >
      该不该拉、进度、结束文案。
      
  en: >
      该不该拉、进度、结束文案。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.607Z"
fingerprint: 96d13e91fc837978cd157c91562f4466f25105f33acb7e79ec4ada7359b8fc96
source:
  - path: "endfieldmodcontroller/usecases/session/index_tasks.py"
    line: 1
    end_line: 274
apis:
  - protocol: rpc
    path: "session.index_tasks.installed_source_ok"
    description:
      zh: >
          对外接口 installed_source_ok
          
      en: >
          Public entry installed_source_ok
          
  - protocol: rpc
    path: "session.index_tasks.installed_time"
    description:
      zh: >
          对外接口 installed_time
          
      en: >
          Public entry installed_time
          
  - protocol: rpc
    path: "session.index_tasks.index_action"
    description:
      zh: >
          对外接口 index_action
          
      en: >
          Public entry index_action
          
---
