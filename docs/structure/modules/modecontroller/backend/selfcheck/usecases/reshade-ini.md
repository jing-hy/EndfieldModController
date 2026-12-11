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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.521Z"
fingerprint: 05b52cd52991a275c82cc12e4f58362f631c9b8fc5c78ec7d9681f68338cd27b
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
