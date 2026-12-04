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
      
revision: 01c9067c44c96d7124d3def7d7a09812f0339e8c
updated_at: "2026-12-04T17:00:58.147Z"
fingerprint: 173cd3ad7af81b86bb4e9066bda15d537d0871fa55551741212f2b850a9296c1
source:
  - path: "endfieldmodcontroller/downloads.py"
apis: []
---
