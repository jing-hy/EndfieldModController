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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.490Z"
fingerprint: f3f4dee9084c9609a8ce5140a69612fca7ad50ea197b942f9426365a9f38aa88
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
