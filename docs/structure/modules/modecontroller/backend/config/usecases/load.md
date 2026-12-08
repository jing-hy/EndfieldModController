---
uid: 28ca793a
id: modecontroller.backend.config.usecases.load
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "配置加载顺序", en: "Config Load Order"}
description:
  zh: >
      从磁盘到内存的顺序只写在这一处：没有文件就造默认（内嵌补齐 + 落盘）、读坏就隔离重建、known 过滤、迁移链、数据根自愈、留空回填、浅探测补齐、落盘、清脏标记。顺序错一步的后果都写在旁边（迁移必须排在自填之前；加载结束必须非脏，否则设置即时生效会永久失效）。
      
  en: >
      The one place that orders disk to memory: build defaults when missing, quarantine and rebuild when unreadable, filter unknown keys, run the migration chain, self-heal the data root, refill blanks, top up with a shallow probe, save, clear the dirty flag. Each ordering rule has its failure written beside it.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:46:45.543Z"
fingerprint: 47f11fd2b88ab4948cd14fad230c513d9f95af6081b1d765a52a2e69a467e7a3
source:
  - path: "endfieldmodcontroller/usecases/config/load.py"
    line: 1
    end_line: 118
apis:
  - protocol: rpc
    path: "config.usecases.load:load"
    description:
      zh: >
          读配置的完整顺序
          
      en: >
          The full load order
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases.migrate
    label: {zh: "跑一次性迁移", en: "Runs migrations"}
  - kind: call
    to: modecontroller.backend.config.usecases.relocate
    label: {zh: "先自愈旧数据根", en: "Self-heals data root"}
  - kind: call
    to: modecontroller.backend.config.usecases.autofill
    label: {zh: "再补齐留空字段", en: "Fills blank fields"}
  - kind: call
    to: modecontroller.backend.config.usecases.persist
    label: {zh: "最后落盘", en: "Persists last"}
  - kind: call
    to: modecontroller.backend.config.paths
    label: {zh: "算当前数据根", en: "Computes data root"}
---
