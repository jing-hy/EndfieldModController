---
uid: 5f0a0001
id: modecontroller.backend.store
parent: modecontroller.backend
tags: [store, gamebanana, download]
name: {zh: "Mod 商城与下载队列", en: "Mod Store & Download Queue"}
description:
  zh: >
      程序内的 Mod 商城数据层与下载任务模型：从香蕉网（GameBanana）取列表/分类/详情/图片，并把下载任务归一化成统一结构供界面与队列消费。只消费站点的元数据与链接，不镜像、不再分发任何文件。
      
  en: >
      In-app mod store data layer and download-task model: pulls listings, categories, details and images from GameBanana, and normalises download tasks into one shape for the UI and the queue. Consumes metadata and links only; never mirrors or redistributes files.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.899Z"
fingerprint: 583649deb6aca9eb3f6ce0b7c0215c21c2092228aca09f1ed2b83ebb6c2907de
source:
  - path: "endfieldmodcontroller/modstore.py"
    line: 1
    end_line: 1357
  - path: "endfieldmodcontroller/downloads.py"
    line: 1
    end_line: 273
---
