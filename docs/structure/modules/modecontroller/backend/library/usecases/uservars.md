---
uid: 21af8c27
id: modecontroller.backend.library.usecases.uservars
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "用户变量写入", en: "User Variable Writes"}
description:
  zh: >
      d3dx_user.ini 定位与写入、动作入队。
      
  en: >
      d3dx_user.ini 定位与写入、动作入队。
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.341Z"
fingerprint: 341d75f4b951cdb455fab473cecc19467b46351d71074421ce385633f033e6a1
source:
  - path: "endfieldmodcontroller/usecases/library/uservars.py"
    line: 1
    end_line: 63
apis:
  - protocol: rpc
    path: "locate_d3dx_user_ini"
    description:
      zh: >
          对外接口 locate_d3dx_user_ini
          
      en: >
          Public entry locate_d3dx_user_ini
          
  - protocol: rpc
    path: "set_user_var"
    description:
      zh: >
          对外接口 set_user_var
          
      en: >
          Public entry set_user_var
          
  - protocol: rpc
    path: "read_user_var"
    description:
      zh: >
          对外接口 read_user_var
          
      en: >
          Public entry read_user_var
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
