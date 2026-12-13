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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.983Z"
fingerprint: 6e0831d29bc24aec1a5d73ef0a943b562f6a340985bda7af0301ac0bc339b5fb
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
