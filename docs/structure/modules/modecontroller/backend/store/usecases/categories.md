---
uid: 5f0ab205
id: modecontroller.backend.store.usecases.categories
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城分类树", en: "Store Category Tree"}
description:
  zh: >
      根分类 → Skins → Operators → 角色；七天缓存 + schema 版本校验；拉不到就静默回退上次缓存，没有缓存才如实抛错。
      
  en: >
      Roots, Skins, Operators, characters; seven-day cache with a schema check; on failure it silently falls back to the last cache and only raises when there is none.
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.734Z"
fingerprint: b8595459835f5a2d73388f6d3db7f9df5527f6e9a74891417b30effc8368b9e9
source:
  - path: "endfieldmodcontroller/usecases/store/categories.py"
    line: 1
    end_line: 126
apis:
  - protocol: http
    method: GET
    path: "/apiv11/Mod/Categories"
    description:
      zh: >
          分类树（根分类 → 角色）
          
      en: >
          Category tree
          
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "发请求与读写缓存", en: "Requests and cache IO"}
  - kind: call
    to: modecontroller.backend.store.usecases.records
    label: {zh: "分类记录解析", en: "Category rows"}
  - kind: call
    to: modecontroller.backend.store.usecases.names
    label: {zh: "角色中文名", en: "Character names"}
  - kind: reference
    to: modecontroller.backend.store.interface.paths
    label: {zh: "缓存落点", en: "Cache location"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "TTL 与 schema", en: "TTL and schema"}
---
