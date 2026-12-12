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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.701Z"
fingerprint: 742f9347fe011ccd8b3d9b4d7a5b47299572c8519171043c17794347024680d2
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
