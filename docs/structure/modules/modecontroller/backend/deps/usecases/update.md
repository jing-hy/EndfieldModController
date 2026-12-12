---
uid: "4101e285"
id: modecontroller.backend.deps.usecases.update
parent: modecontroller.backend.deps.usecases
tags: [refactor-v2]
name: {zh: "单条更新", en: "Single Update"}
description:
  zh: >
      跳过 → 安全落点 → 比版本 → 下载 → 落位 → 写 marker。
      
  en: >
      Skip, safe target, compare versions, download, place, write the marker.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.704Z"
fingerprint: 3aa4201215e73d5b43ea3551a6f3a78305531f254301f42ba56920b7a21f086d
source:
  - path: "endfieldmodcontroller/usecases/deps/update.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.update.update_dependency"
    description:
      zh: >
          更新一条依赖。
          
      en: >
          Update one dependency.
          
---
