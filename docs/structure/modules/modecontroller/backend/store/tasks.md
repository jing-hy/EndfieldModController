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
      
revision: ba25faff386a2e782de9a5920aaef53c9a298a53
updated_at: "2026-12-12T05:02:24.371Z"
fingerprint: 53be7de77a5fcab2dfaea6b7b7aa6066e9d944a70e434db04c0db1f535ad86a7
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
