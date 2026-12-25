---
uid: 9c6a1d43
id: modecontroller.backend.store.usecases.compat
parent: modecontroller.backend.store.usecases
tags: [store]
name: {zh: "商城兼容性初筛（可能不支持标签）", en: "Store Compatibility Screening"}
description:
  zh: >
      按文件列表与标题/简介/正文规则纯判断商城 Mod 是否可能不被当前加载链路支持（如仅含 .bem、缺少 ini、注明 Better Endfield 或 EFF 专用），并管理缓存条目合并。

  en: >
      Pure screening of store mods that may be unsupported by the current loader chain (e.g. .bem only without .ini, Better Endfield or EFF-only hints) and cache payload updates.

source:
  - path: "endfieldmodcontroller/usecases/store/compat.py"
    line: 1
apis:
  - protocol: rpc
    path: "store.compat.detect_unsupported"
    description:
      zh: >
          判定单个商城条目的可能不支持标记与原因
      en: >
          Detect maybe_unsupported flag and reason for a store item
  - protocol: rpc
    path: "store.compat.apply_cached"
    description:
      zh: >
          结合本地缓存与标题初筛为列表条目打标
      en: >
          Apply cached screening result or title heuristic to a list item
  - protocol: rpc
    path: "store.compat.update_cache"
    description:
      zh: >
          更新详情页初筛缓存字典
      en: >
          Update compatibility screening cache dict
---
