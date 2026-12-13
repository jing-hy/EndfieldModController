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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.976Z"
fingerprint: aa606cb30060c7c4eae8ab8a68f7e1243723c5b62258fc8b7304e444483675d6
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
