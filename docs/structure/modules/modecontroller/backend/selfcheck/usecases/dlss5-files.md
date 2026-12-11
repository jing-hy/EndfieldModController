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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.372Z"
fingerprint: 76a539f5fc0fb193bd116b9973f7f552ec6bdcf15edc5b47ee1a8befa643a63a
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_files.py"
    line: 1
    end_line: 260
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
