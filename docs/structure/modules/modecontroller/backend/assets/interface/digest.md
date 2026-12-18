---
uid: a1c0c003
id: modecontroller.backend.assets.interface.digest
parent: modecontroller.backend.assets.interface
tags: [assets, hash]
name: {zh: "资产摘要", en: "Asset Digest"}
description:
  zh: >
      文件 sha256 的唯一入口，复用 fsutil 那一份实现（口径只留一处），保留 progress 回调语义。
      
  en: >
      Single entry point for file sha256, reusing the fsutil implementation so the rule lives in one place; keeps the progress-callback semantics.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.624Z"
fingerprint: 157568dad5bb5183901c48d8be2e6d0d71b8ea3aead41675b27f4502ac226a42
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
