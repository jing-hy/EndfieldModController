---
uid: b1d1400d
id: modecontroller.scripts.fetch-characters
parent: modecontroller.scripts
tags: [data]
name: {zh: "拉取角色表", en: "Fetch Character Table"}
description:
  zh: >
      抓官网干员列表并生成随包的角色表 —— 新装的程序不必联网就已经认识所有角色。
      
  en: >
      Fetch the official operator list and turn it into the bundled character table, so a fresh install already knows every character without a network round trip.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.902Z"
fingerprint: a7cf5760e474f0098e77247e53987d36bb820a127af6eb0c4156d5b653b0509f
source:
  - path: "scripts/fetch_characters.py"
    line: 1
    end_line: 90
apis:
  - protocol: rpc
    path: "scripts.fetch_characters"
    description:
      zh: >
          抓官网干员列表，刷新随包角色表。
          
      en: >
          Fetch the official operator list and refresh the bundled character table.
          
deps:
  - kind: call
    to: modecontroller.backend.data.character-alias
    label: {zh: "写角色表", en: "Writes char table"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
