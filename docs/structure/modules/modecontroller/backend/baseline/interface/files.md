---
uid: d2494077
id: modecontroller.backend.baseline.interface.files
parent: modecontroller.backend.baseline.interface
tags: [baseline]
name: {zh: "清单与文件原语", en: "Manifest & File Primitives"}
description:
  zh: >
      读写下 baseline 清单与官方清单、sha256/md5 与大小、复制、旧基线轮转、原子写。
      
  en: >
      读写下 baseline 清单与官方清单、sha256/md5 与大小、复制、旧基线轮转、原子写。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.612Z"
fingerprint: b03fdf5ec084b5852d9c9184f448217d2091a921b2b8e626bfcef816d4a6e126
source:
  - path: "endfieldmodcontroller/baseline/files.py"
apis:
  - protocol: rpc
    path: "baseline.files.read_json"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.files.rotate_prev"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.interface.constants
    label: {zh: "调用", en: "Calls"}
---
