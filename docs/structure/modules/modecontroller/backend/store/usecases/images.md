---
uid: 5f0ab208
id: modecontroller.backend.store.usecases.images
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城图片准备", en: "Store Image Preparation"}
description:
  zh: >
      已缓存直接给本地 URL；缺的丢后台线程逐张出现；同一批在飞时不重复起任务；单张失败不影响其它。
      
  en: >
      Cached images return a local URL immediately; missing ones go to a background thread so they appear one by one; an in-flight batch is never duplicated; one failure never blocks the rest.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.983Z"
fingerprint: c83f1e829793e50c862c226cf8529af9047825094a2404137f1e276d0d3735fa
source:
  - path: "endfieldmodcontroller/usecases/store/images.py"
    line: 1
    end_line: 83
apis:
  - protocol: rpc
    path: "store.images.prepare_images"
    description:
      zh: >
          确保这批图都在本地，并返回**可以直接交给 `<img src>` 的本地 URL**。
          
      en: >
          Public entry prepare_images of Store Image Preparation.
          
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "图片与后台线程", en: "Images and tasks"}
---
