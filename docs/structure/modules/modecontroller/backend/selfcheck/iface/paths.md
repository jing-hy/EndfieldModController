---
uid: c8109d0b
id: modecontroller.backend.selfcheck.iface.paths
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "路径定位", en: "Path Resolution"}
description:
  zh: >
      游戏/运行/ReShade 目录定位。
      
  en: >
      游戏/运行/ReShade 目录定位。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.518Z"
fingerprint: 13888f6164ee346cfeecf4ef6e0dcb97f782bcbec3a98168c892c462074fb9da
source:
  - path: "endfieldmodcontroller/selfcheck/paths.py"
    line: 1
    end_line: 81
apis:
  - protocol: rpc
    path: "selfcheck.paths.projectroot"
    description:
      zh: >
          对外接口 project_root
          
      en: >
          Public entry project_root
          
  - protocol: rpc
    path: "selfcheck.paths.dlss5dir"
    description:
      zh: >
          对外接口 dlss5_dir
          
      en: >
          Public entry dlss5_dir
          
  - protocol: rpc
    path: "selfcheck.paths.dlss5ini"
    description:
      zh: >
          对外接口 dlss5_ini
          
      en: >
          Public entry dlss5_ini
          
---
