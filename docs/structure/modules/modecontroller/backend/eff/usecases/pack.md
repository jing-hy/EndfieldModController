---
uid: 1a48b6a8
id: modecontroller.backend.eff.usecases.pack
parent: modecontroller.backend.eff.usecases
tags: [eff-integration]
name: {zh: "EFF 包导入用例", en: "EFF Pack Usecase"}
description:
  zh: >
      校验并导入本地 EFF 安装包或触发内置下载补齐。
      
  en: >
      Validate and import local EFF archive or trigger builtin download.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.284Z"
fingerprint: 7a8c5fe82051e295cb59a2cfdae4bdfba31ba219a7bd7f3ec33e4c8a48aaf4a7
source:
  - path: "endfieldmodcontroller/usecases/eff/pack.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.pack.import_pack"
    description:
      zh: >
          导入 EFF 压缩包
          
      en: >
          Import EFF zip archive
          
---
