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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.687Z"
fingerprint: ca606cda0f615899e4186266e80a1999ce30807ebb841e9dea2e76b959637807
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
