---
uid: b1109528
id: modecontroller.backend.selfcheck.usecases.dlss5-files
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "DLSS5 文件与 shader", en: "DLSS5 Files"}
description:
  zh: >
      底座文件、shader/贴图清单与补齐。
      
  en: >
      底座文件、shader/贴图清单与补齐。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: e7536587e7f7322091c68d672a150b442dd5d48ae36ec4ee5706280b2c3f403b
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_files.py"
    line: 1
    end_line: 274
apis:
  - protocol: rpc
    path: "selfcheck.dlss5files.checkdlss5dir"
    description:
      zh: >
          对外接口 check_dlss5_dir
          
      en: >
          Public entry check_dlss5_dir
          
  - protocol: rpc
    path: "selfcheck.dlss5files.checkdlss5shaders"
    description:
      zh: >
          对外接口 check_dlss5_shaders
          
      en: >
          Public entry check_dlss5_shaders
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
