---
uid: 5f0ab109
id: modecontroller.backend.store.interface.cache
parent: modecontroller.backend.store.interface
tags: [store, gamebanana, cache]
name: {zh: "商城内存缓存", en: "Store Memory Cache"}
description:
  zh: >
      按文件修改时间与大小对商城全量索引、各档位分类计数与兼容标记做进程内缓存，避免翻页/筛选反复读盘解析。
  en: >
      In-process cache for the store index, per-mode category counts, and compatibility flags, invalidated by file mtime and size.
revision: pending
updated_at: "2026-12-25T11:21:00.000Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/store/cache.py"
    line: 1
    end_line: 61
---
