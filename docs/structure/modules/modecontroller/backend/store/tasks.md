---
uid: 5f0a0003
id: modecontroller.backend.store.tasks
parent: modecontroller.backend.store
tags: [download, task, normalise]
name: {zh: "下载任务整形", en: "Download Task Model"}
description:
  zh: >
      把 Mod 下载与组件下载两类任务归一化成同一结构（状态、进度、速度、日志尾巴、封面），供下载页的任务列表与侧栏活跃数徽标共同消费。纯整形，不含任何下载或网络动作。
      
  en: >
      Normalises Mod downloads and component downloads into one task shape (status, progress, speed, log tail, cover) consumed by the downloads page and the sidebar badge. Pure shaping; performs no downloading.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.569Z"
fingerprint: 75b7e6030dde3dd4e629ead61a5c582211356a80a177d392feca20a67d3bdc6a
source:
  - path: "endfieldmodcontroller/downloads.py"
    line: 1
    end_line: 273
apis:
  - protocol: rpc
    path: "store.tasks.ACTIVE_STATUSES"
    description:
      zh: >
          ACTIVE_STATUSES
          
      en: >
          ACTIVE_STATUSES
          
---
