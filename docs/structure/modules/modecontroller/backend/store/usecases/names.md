---
uid: 5f0ab203
id: modecontroller.backend.store.usecases.names
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "角色名中文化", en: "Character Names"}
description:
  zh: >
      英文角色名 → 中文显示名：复用下载入库的同一份别名表，正确处理 (F)/(M) 后缀；认不出来就原样返回、不猜。
      
  en: >
      English character name to Chinese display name using the same alias table as ingest, with correct (F)/(M) suffixes; unknown names are returned unchanged, never guessed.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.984Z"
fingerprint: d05b4c0d4c5c0bb2e1af6414f042cf80755be962a9acc7e9de3e8bb199f28a1e
source:
  - path: "endfieldmodcontroller/usecases/store/names.py"
    line: 1
    end_line: 68
apis:
  - protocol: rpc
    path: "store.names.chinese_character"
    description:
      zh: >
          香蕉网的英文角色名 → 中文显示名。
          
      en: >
          Public entry chinese_character of Character Names.
          
  - protocol: rpc
    path: "store.names.resolver"
    description:
      zh: >
          给 `records.normalize()` 用的注入式角色名解析（一次请求内复用同一份表）。
          
      en: >
          Public entry resolver of Character Names.
          
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "别名表端口", en: "Alias table port"}
---
