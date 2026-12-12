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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.514Z"
fingerprint: 2a42630efe9eb4908ac871b5de1998dafaf82ea5169bddea14e64cc1ef3b0f45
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
