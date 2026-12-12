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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.688Z"
fingerprint: fed82414f7141b1be12e9997cb8619fd187bbd6d62fe696ad0241e81b748b349
source:
  - path: "endfieldmodcontroller/selfcheck/files.py"
    line: 1
    end_line: 183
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
