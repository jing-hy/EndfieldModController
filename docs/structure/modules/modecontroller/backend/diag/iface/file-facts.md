---
uid: 3b5a79ba
id: modecontroller.backend.diag.iface.file-facts
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "文件事实", en: "File Facts"}
description:
  zh: >
      大小/时间/哈希、尾部读、目录清单、ini 段截取。
      
  en: >
      大小/时间/哈希、尾部读、目录清单、ini 段截取。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.332Z"
fingerprint: f1f6dd2f3fe210154015b7f1d609ae19e96bd04820cbc15dfc4825f5a7a39d91
source:
  - path: "endfieldmodcontroller/diag/file_facts.py"
    line: 1
    end_line: 198
apis:
  - protocol: rpc
    path: "is_file"
    description:
      zh: >
          对外接口 is_file
          
      en: >
          Public entry is_file
          
  - protocol: rpc
    path: "is_dir"
    description:
      zh: >
          对外接口 is_dir
          
      en: >
          Public entry is_dir
          
  - protocol: rpc
    path: "exists"
    description:
      zh: >
          对外接口 exists
          
      en: >
          Public entry exists
          
---
