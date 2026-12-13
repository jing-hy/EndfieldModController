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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.983Z"
fingerprint: a44f54f3a5c1caae31465344aad6ae471e08c11ec303e6798a5641037129d562
source:
  - path: "endfieldmodcontroller/usecases/store/index.py"
    line: 1
    end_line: 273
apis:
  - protocol: rpc
    path: "store.index.index_state"
    description:
      zh: >
          索引的**可信状态**（条数 / 站点总数 / 是否完整 / 多久以前拿的 / 失败页）。
          
      en: >
          Public entry index_state of Store Index Refresh.
          
  - protocol: rpc
    path: "store.index.load_index"
    description:
      zh: >
          读本地索引（读不到/坏了当空 —— 状态文件坏了只该导致"这次当没有"）。
          
      en: >
          Public entry load_index of Store Index Refresh.
          
  - protocol: rpc
    path: "store.index.index_age"
    description:
      zh: >
          这份索引距今多少秒（没有索引时等于"很久以前"）。
          
      en: >
          Public entry index_age of Store Index Refresh.
          
  - protocol: rpc
    path: "store.index.build_index"
    description:
      zh: >
          把所有 Mod 拉一遍（2026-11-07 实测站点 796 条 = 16 页 × 50）。
          
      en: >
          Public entry build_index of Store Index Refresh.
          
  - protocol: rpc
    path: "store.index.ensure_index"
    description:
      zh: >
          确保本地索引可用（新鲜就直接用；拉失败**静默回退旧缓存**）。
          
      en: >
          Public entry ensure_index of Store Index Refresh.
          
  - protocol: rpc
    path: "store.index.head_refresh"
    description:
      zh: >
          **增量刷新**：只拉最上面几页，把新 Mod 并进本地索引，其余条目一条都不动。
          
      en: >
          Public entry head_refresh of Store Index Refresh.
          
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
