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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.730Z"
fingerprint: e6c2ce3c12812bce0294ba5c5a0af81e2a5bf3bce1bef9532567874c919e4589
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
