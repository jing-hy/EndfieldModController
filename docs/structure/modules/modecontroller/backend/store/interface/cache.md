---
uid: 7c2e91ab
id: modecontroller.backend.store.interface.cache
parent: modecontroller.backend.store.interface
tags: [store, cache]
name: {zh: "商城缓存读取", en: "Store Cache Reader"}
description:
  zh: >
      按文件修改时间与大小缓存全量索引、兼容性缓存与小型侧车 JSON（缺失同样缓存，避免重复读盘）。
      
  en: >
      Caches full index, compatibility cache and small sidecar JSON files by mtime and size (including missing files to avoid repeated disk reads).
      
source:
  - path: "endfieldmodcontroller/store/cache.py"
    line: 1
    end_line: 87
---
