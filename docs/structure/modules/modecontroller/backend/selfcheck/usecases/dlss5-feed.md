---
uid: 4af5b8ae
id: modecontroller.backend.selfcheck.usecases.dlss5-feed
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "DLSS5 feed 与 NRStyle", en: "DLSS5 Feed"}
description:
  zh: >
      自带 DLSS 时停用喂帧、NRStyle 只读不改。
      
  en: >
      自带 DLSS 时停用喂帧、NRStyle 只读不改。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.575Z"
fingerprint: 3182ff032a958f0a8126d11aef680be472d3710d588d64953aea2c42180cf325
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_feed.py"
    line: 1
    end_line: 172
apis:
  - protocol: rpc
    path: "selfcheck.dlss5feed.checkdlss5feedredundant"
    description:
      zh: >
          对外接口 check_dlss5_feed_redundant
          
      en: >
          Public entry check_dlss5_feed_redundant
          
  - protocol: rpc
    path: "selfcheck.dlss5feed.checkdlss5nrstyle"
    description:
      zh: >
          对外接口 check_dlss5_nrstyle
          
      en: >
          Public entry check_dlss5_nrstyle
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
