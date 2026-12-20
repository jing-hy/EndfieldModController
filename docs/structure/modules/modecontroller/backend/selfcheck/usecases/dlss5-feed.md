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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 1658c5a87e8a731b9de4ddcff099835f316d743a83e9696c515b79ca7e19de72
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_feed.py"
    line: 1
    end_line: 171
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
