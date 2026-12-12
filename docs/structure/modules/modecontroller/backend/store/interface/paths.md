---
uid: 5f0ab104
id: modecontroller.backend.store.interface.paths
parent: modecontroller.backend.store.interface
tags: [store, gamebanana]
name: {zh: "商城缓存落点", en: "Store Cache Paths"}
description:
  zh: >
      缓存落在哪：全量索引、分类树、批量扫描结果、图片目录与按源 URL 哈希命名的图片文件名。纯推导，不读不写。
      
  en: >
      Where caches live: the index, the category tree, the batch-scan result, the image directory and URL-hashed image file names. Pure derivation, no IO.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.582Z"
fingerprint: 567092a12980785cf5b4421887dd0f55bcb76b37e776b165459e5b410eeefe7e
source:
  - path: "endfieldmodcontroller/store/paths.py"
    line: 1
    end_line: 42
apis:
  - protocol: file
    path: "runtime/_state/modstore_index.json"
    description:
      zh: >
          全量索引缓存
          
      en: >
          Full index cache
          
  - protocol: file
    path: "runtime/_state/modstore_categories.json"
    description:
      zh: >
          分类树缓存
          
      en: >
          Category tree cache
          
  - protocol: file
    path: "runtime/_state/modstore_updates.json"
    description:
      zh: >
          批量扫描结果
          
      en: >
          Batch-scan result
          
---
