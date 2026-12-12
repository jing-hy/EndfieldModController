---
uid: a39c1728
id: modecontroller.backend.appupdate.usecases.pending
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "待安装判据", en: "Pending Verdicts"}
description:
  zh: >
      是不是最新那一份、已是最新、装过没生效。
      
  en: >
      Whether it is the current release, already up to date, or installed without effect.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.611Z"
fingerprint: 3c07bab8815dd9e3b166215db8e2c1892f55ed901bb19b5fef148058f3bf0f9d
source:
  - path: "endfieldmodcontroller/usecases/appupdate/pending.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.pending.pending_payload"
    description:
      zh: >
          待安装的包。
          
      en: >
          The pending payload.
          
---
