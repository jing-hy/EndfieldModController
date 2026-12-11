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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.691Z"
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
