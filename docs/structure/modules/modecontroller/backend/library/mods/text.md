---
uid: 7a17d9ec
id: modecontroller.backend.library.mods.text
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "文本与标识", en: "Text and Identifiers"}
description:
  zh: >
      读文本、哈希、安全文件名、TSV 单元格、稳定 id、变量名归一。
      
  en: >
      读文本、哈希、安全文件名、TSV 单元格、稳定 id、变量名归一。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.663Z"
fingerprint: 2b0e3cadcc3fb5bc169485bc47529317e6faf09cee144c78d075a17b9ff0035d
source:
  - path: "endfieldmodcontroller/mods/text.py"
    line: 1
    end_line: 102
apis:
  - protocol: rpc
    path: "read_text"
    description:
      zh: >
          对外接口 read_text
          
      en: >
          Public entry read_text
          
  - protocol: rpc
    path: "sha256_text"
    description:
      zh: >
          对外接口 sha256_text
          
      en: >
          Public entry sha256_text
          
  - protocol: rpc
    path: "safe_name"
    description:
      zh: >
          对外接口 safe_name
          
      en: >
          Public entry safe_name
          
---
