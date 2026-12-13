---
uid: 8ed83200
id: modecontroller.backend.selfcheck.usecases.dlss5-preset
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "DLSS5 preset", en: "DLSS5 Preset"}
description:
  zh: >
      technique 与运动矢量来源。
      
  en: >
      technique 与运动矢量来源。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.976Z"
fingerprint: 88f323063e98d084db2b41bd5f5f280df2f60c3feeb776a468a054262ab10181
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_preset.py"
    line: 1
    end_line: 236
apis:
  - protocol: rpc
    path: "selfcheck.dlss5preset.checkdlss5preset"
    description:
      zh: >
          对外接口 check_dlss5_preset
          
      en: >
          Public entry check_dlss5_preset
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
