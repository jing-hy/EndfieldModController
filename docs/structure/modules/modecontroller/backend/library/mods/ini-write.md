---
uid: 411283fa
id: modecontroller.backend.library.mods.ini-write
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "用户变量读写", en: "User Variable IO"}
description:
  zh: >
      d3dx_user.ini 里按命名空间读写变量。
      
  en: >
      d3dx_user.ini 里按命名空间读写变量。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.544Z"
fingerprint: bce6f645f87622887b94573e115cde8be4977f21478187fc30ad4c0e37443ac8
source:
  - path: "endfieldmodcontroller/mods/ini_write.py"
    line: 1
    end_line: 147
apis:
  - protocol: rpc
    path: "ini_write.set_user_var"
    description:
      zh: >
          对外接口 set_user_var
          
      en: >
          Public entry set_user_var
          
  - protocol: rpc
    path: "ini_write.read_user_var"
    description:
      zh: >
          对外接口 read_user_var
          
      en: >
          Public entry read_user_var
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "同层原语", en: "sibling primitive"}
---
