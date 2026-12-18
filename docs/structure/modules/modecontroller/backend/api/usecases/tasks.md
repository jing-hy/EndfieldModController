---
uid: febdf1ae
id: modecontroller.backend.api.usecases.tasks
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "任务调度", en: "Task Scheduling"}
description:
  zh: >
      Mod 下载 / 组件更新 / 自更新 的阶段、进度聚合、取消与失效。
      
  en: >
      Mod 下载 / 组件更新 / 自更新 的阶段、进度聚合、取消与失效。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.610Z"
fingerprint: 88a02f346242003554fbd500a4bd9c6c0aed0811f2d6aafadb61d552bcf78c12
source:
  - path: "endfieldmodcontroller/usecases/session/tasks.py"
    line: 1
    end_line: 485
apis:
  - protocol: rpc
    path: "session.tasks.queue_item"
    description:
      zh: >
          对外接口 queue_item
          
      en: >
          Public entry queue_item
          
  - protocol: rpc
    path: "session.tasks.split_new_links"
    description:
      zh: >
          对外接口 split_new_links
          
      en: >
          Public entry split_new_links
          
  - protocol: rpc
    path: "session.tasks.start_batch"
    description:
      zh: >
          对外接口 start_batch
          
      en: >
          Public entry start_batch
          
---
