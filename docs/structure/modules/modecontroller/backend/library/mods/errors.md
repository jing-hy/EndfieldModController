---
uid: "04099761"
id: modecontroller.backend.library.mods.errors
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "异常类型", en: "Error Types"}
description:
  zh: >
      Mod 库的异常族：路径越界、ini 解析失败。
      
  en: >
      Mod 库的异常族：路径越界、ini 解析失败。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.505Z"
fingerprint: ad142b78bf56b2139ec92e3288e6d94987f368b252a9cfa259aa5747ab93cd8c
source:
  - path: "endfieldmodcontroller/mods/errors.py"
    line: 1
    end_line: 22
apis:
  - protocol: rpc
    path: "EndfieldModControllerError"
    description:
      zh: >
          对外接口 EndfieldModControllerError
          
      en: >
          Public entry EndfieldModControllerError
          
  - protocol: rpc
    path: "PathGuardError"
    description:
      zh: >
          对外接口 PathGuardError
          
      en: >
          Public entry PathGuardError
          
  - protocol: rpc
    path: "IniParseError"
    description:
      zh: >
          对外接口 IniParseError
          
      en: >
          Public entry IniParseError
          
---
