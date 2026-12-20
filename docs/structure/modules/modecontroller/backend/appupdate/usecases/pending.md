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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 7c73ef764456ba5b2c7b89bc5e54237f684c7f44461f3ab24a2df2764cb6646c
source:
  - path: "endfieldmodcontroller/usecases/appupdate/pending.py"
    line: 1
    end_line: 113
apis:
  - protocol: rpc
    path: "appupdate.pending.pending_payload"
    description:
      zh: >
          待安装的包。
          
      en: >
          The pending payload.
          
---
