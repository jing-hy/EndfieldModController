---
uid: 5f0ab206
id: modecontroller.backend.store.usecases.detail
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城详情", en: "Store Detail"}
description:
  zh: >
      单个 Mod 详情：瘦查询字段白名单、字段漂移回退全量接口、文件按时间排序、按 _aFiles 重判 has_files、四档预览图（详情不用 100px）。
      
  en: >
      One mod in detail: slim field whitelist, fallback to the full profile page when it drifts, files sorted by time, has_files re-judged from _aFiles, four image tiers (never 100px for detail).
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:14:48.032Z"
fingerprint: 4b8d8f1bd07f6916772d1baeb5e382c47478638b55bb76eec1a0f9643e06ead9
source:
  - path: "endfieldmodcontroller/usecases/store/detail.py"
    line: 1
    end_line: 105
apis:
  - protocol: http
    method: GET
    path: "/apiv11/Mod/{id}"
    description:
      zh: >
          单条详情（瘦查询字段白名单）
          
      en: >
          Single mod detail (slim whitelist)
          
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "发请求", en: "Via ports"}
  - kind: call
    to: modecontroller.backend.store.usecases.records
    label: {zh: "归一化与纯文本", en: "Normalise and plain text"}
  - kind: call
    to: modecontroller.backend.store.usecases.names
    label: {zh: "角色中文名", en: "Character names"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "字段白名单", en: "Field whitelist"}
  - kind: reference
    to: modecontroller.backend.store.interface.errors
    label: {zh: "回退判据", en: "Fallback trigger"}
---
