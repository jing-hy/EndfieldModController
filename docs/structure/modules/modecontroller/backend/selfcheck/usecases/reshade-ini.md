---
uid: e6a0e2c3
id: modecontroller.backend.selfcheck.usecases.reshade-ini
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "ReShade ini 规则", en: "ReShade Ini Rules"}
description:
  zh: >
      缺项重建、中文语言、MV provider、NR 延后到相机 hook。
      
  en: >
      缺项重建、中文语言、MV provider、NR 延后到相机 hook。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.978Z"
fingerprint: 2d75e80b8683292454b757143cd74def19f624014094a043324417ea354f30ad
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/reshade_ini.py"
    line: 1
    end_line: 198
apis:
  - protocol: rpc
    path: "selfcheck.reshadeini.checkreshadeini"
    description:
      zh: >
          对外接口 check_reshade_ini
          
      en: >
          Public entry check_reshade_ini
          
  - protocol: rpc
    path: "selfcheck.reshadeini.checkdefernruntilcamerahook"
    description:
      zh: >
          对外接口 check_defer_nr_until_camera_hook
          
      en: >
          Public entry check_defer_nr_until_camera_hook
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
