---
uid: 01bb61ce
id: modecontroller.backend.selfcheck.iface.files
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "文件与素材", en: "Files and Assets"}
description:
  zh: >
      素材来源、找文件/找插件、带备份的解压。
      
  en: >
      素材来源、找文件/找插件、带备份的解压。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 41415aa687824c568314ca586daaab822d312118062d0b8192ed07359a03b292
source:
  - path: "endfieldmodcontroller/selfcheck/files.py"
    line: 1
    end_line: 189
apis:
  - protocol: rpc
    path: "selfcheck.files.isfile"
    description:
      zh: >
          对外接口 is_file
          
      en: >
          Public entry is_file
          
  - protocol: rpc
    path: "selfcheck.files.isdir"
    description:
      zh: >
          对外接口 is_dir
          
      en: >
          Public entry is_dir
          
  - protocol: rpc
    path: "selfcheck.files.statsize"
    description:
      zh: >
          对外接口 stat_size
          
      en: >
          Public entry stat_size
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
