---
uid: 599f49f0
id: modecontroller.backend.activation.staging.files
parent: modecontroller.backend.activation.staging
tags: [activation]
name: {zh: "文件原语", en: "File Primitives"}
description:
  zh: >
      目录复制与删除、原子文本写、目录廉价指纹（文件数-总字节）。删不掉时如实抛出，不静默放过。
      
  en: >
      目录复制与删除、原子文本写、目录廉价指纹（文件数-总字节）。删不掉时如实抛出，不静默放过。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.600Z"
fingerprint: cb86d900333a88a1dc310545aa3e887f4c1607c0d4c916624cf6bf644b6b7beb
source:
  - path: "endfieldmodcontroller/staging/files.py"
apis:
  - protocol: rpc
    path: "staging.files.resolve"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "staging.files.copy_tree"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
