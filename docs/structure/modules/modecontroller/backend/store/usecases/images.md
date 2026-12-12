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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.852Z"
fingerprint: 675e1bce62105a1e73ee93e92c270cbb6096e87d79e9fb21d93a5291bbabc1fe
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
