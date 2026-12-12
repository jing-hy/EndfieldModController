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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.513Z"
fingerprint: 06f7f9ddb52ec618af2e730bd1d9ee2d51d45c92b4bc592565e847cba3c5d50a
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
