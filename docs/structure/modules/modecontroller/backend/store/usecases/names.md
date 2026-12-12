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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.584Z"
fingerprint: 74b13babf957a0b93c41c0db7de39d3840ad989b0bd97c16ffd8af9f38f64274
source:
  - path: "endfieldmodcontroller/usecases/store/names.py"
    line: 1
    end_line: 68
apis: []
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "别名表端口", en: "Alias table port"}
---
