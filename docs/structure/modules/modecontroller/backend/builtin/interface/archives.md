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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.319Z"
fingerprint: 85c901972f486c3ca04d11e3564fb5b63768523d23103b744b2b3bfec70fff33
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
