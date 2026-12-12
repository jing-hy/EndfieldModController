---
uid: b19c3deb
id: modecontroller.backend.builtin.interface.archives
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "取回与解包", en: "Fetch & Unpack"}
description:
  zh: >
      取回资产、解包、按 basename 挑成员、逐文件原子合并（旧版本文件要先删干净）。
      
  en: >
      取回资产、解包、按 basename 挑成员、逐文件原子合并（旧版本文件要先删干净）。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.494Z"
fingerprint: 91987431c66963361c7b3997f4861c6fd7c520382fb0722d947325bce0e4d1ae
source:
  - path: "endfieldmodcontroller/builtin/archives.py"
apis:
  - protocol: rpc
    path: "builtin.archives.fetch"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.archives.merge_tree"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.interface.files
    label: {zh: "调用", en: "Calls"}
---
