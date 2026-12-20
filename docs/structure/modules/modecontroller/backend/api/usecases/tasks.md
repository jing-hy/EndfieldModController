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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: b09dd55f158aa1955c25bbadf8d712a42a8c37581ed89e3a95767963f0e339d0
source:
  - path: "endfieldmodcontroller/usecases/session/tasks.py"
    line: 1
    end_line: 523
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
