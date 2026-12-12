---
uid: 5f0ab207
id: modecontroller.backend.store.usecases.index-refresh
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城索引刷新", en: "Store Index Refresh"}
description:
  zh: >
      全量索引与增量刷新：每页重试不 fail-fast；残缺与旧缓存按 id 合并并标 complete=False；完整 24h / 残缺 10min 两档 TTL；全量与增量共用一把读写锁。
      
  en: >
      Full index and incremental refresh: per-page retries without fail-fast, merge-on-incomplete with complete=False, a 24 h versus 10 min TTL, and one shared read-modify-write lock.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.569Z"
fingerprint: 90f218fff255c892f400d8f7119283161abb5642ae9f4b173e74c155fe92b8db
source:
  - path: "endfieldmodcontroller/usecases/store/index.py"
    line: 1
    end_line: 273
apis: []
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "读写缓存", en: "Cache IO"}
  - kind: call
    to: modecontroller.backend.store.usecases.catalog
    label: {zh: "翻页", en: "Pages"}
  - kind: call
    to: modecontroller.backend.store.usecases.records
    label: {zh: "按 id 合并", en: "Merge by id"}
  - kind: reference
    to: modecontroller.backend.store.interface.paths
    label: {zh: "索引落点", en: "Index location"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "TTL 与重试", en: "TTL and retries"}
  - kind: reference
    to: modecontroller.backend.store.interface.errors
    label: {zh: "忙时拒绝", en: "Busy rejection"}
---
