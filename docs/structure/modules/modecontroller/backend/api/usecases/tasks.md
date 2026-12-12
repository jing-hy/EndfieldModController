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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.642Z"
fingerprint: d7e913dea4c741e586bf56e024a7c7003f1510a427b42285999f5a8e4025cb87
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
