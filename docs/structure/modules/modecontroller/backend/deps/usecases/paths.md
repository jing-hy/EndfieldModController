---
uid: 45064dc7
id: modecontroller.backend.deps.usecases.paths
parent: modecontroller.backend.deps.usecases
tags: [refactor-v2]
name: {zh: "安全落点判据", en: "Safe Placement Verdict"}
description:
  zh: >
      三条拒绝：绝对路径 / 含 .. / 落在库内但不在 _deps 之下。
      
  en: >
      Three rejections: absolute paths, parent-directory escapes, and paths inside the library but outside _deps.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.635Z"
fingerprint: b0df7eb0e092ae0dacdce56a18a748c27f872c97f4099b98d79d881d216a5d3f
source:
  - path: "endfieldmodcontroller/usecases/deps/paths.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.paths.safe_install_dir"
    description:
      zh: >
          校验安装落点。
          
      en: >
          Validate the install target.
          
---
