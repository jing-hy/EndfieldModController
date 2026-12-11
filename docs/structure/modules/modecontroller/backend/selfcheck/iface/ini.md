---
uid: b3da3041
id: modecontroller.backend.selfcheck.iface.ini
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "ini 原语", en: "Ini Primitives"}
description:
  zh: >
      键值改写、preset 行合并、effect 相对路径、段落插入、按模板重建。
      
  en: >
      键值改写、preset 行合并、effect 相对路径、段落插入、按模板重建。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.728Z"
fingerprint: 33a61238c28133842ee4143cfeebfafeaf77a861338b6452086418b8a15ae087
source:
  - path: "endfieldmodcontroller/selfcheck/ini.py"
    line: 1
    end_line: 311
apis:
  - protocol: rpc
    path: "selfcheck.ini.setkey"
    description:
      zh: >
          对外接口 set_key
          
      en: >
          Public entry set_key
          
  - protocol: rpc
    path: "selfcheck.ini.mergeline"
    description:
      zh: >
          对外接口 merge_line
          
      en: >
          Public entry merge_line
          
  - protocol: rpc
    path: "selfcheck.ini.effectrelativepath"
    description:
      zh: >
          对外接口 effect_relative_path
          
      en: >
          Public entry effect_relative_path
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
