---
uid: a1c0c003
id: modecontroller.backend.components.assets-runtime.interface.digest
parent: modecontroller.backend.components.assets-runtime.interface
tags: [assets, hash]
name: {zh: "资产摘要", en: "Asset Digest"}
description:
  zh: >
      文件 sha256 的唯一入口，复用 fsutil 那一份实现（口径只留一处），保留 progress 回调语义。
      
  en: >
      Single entry point for file sha256, reusing the fsutil implementation so the rule lives in one place; keeps the progress-callback semantics.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T17:14:38.370Z"
fingerprint: 1082bd401114f4761b241ef07f8990967a9b9a7c0921cb37c24f930ea8171ce4
source:
  - path: "endfieldmodcontroller/assets/digest.py"
    line: 1
    end_line: 13
apis:
  - protocol: rpc
    path: "sha256_file"
    description:
      zh: >
          文件 sha256（复用 fsutil）
          
      en: >
          File sha256, reusing fsutil
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
