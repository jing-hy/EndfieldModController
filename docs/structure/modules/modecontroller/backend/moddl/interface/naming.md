---
uid: 056ca2fa
id: modecontroller.backend.moddl.interface.naming
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "命名与目录", en: "Naming and Folders"}
description:
  zh: >
      URL 拆解/反解、唯一命名、建目录。
      
  en: >
      URL拆解、唯一命名、建目录。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.533Z"
fingerprint: 79d4a95989f15cfb82a9326d25a93d574fb1c7bdc46aa8822f1768892302bbde
source:
  - path: "endfieldmodcontroller/moddownload/naming.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.naming.file_name_from"
    description:
      zh: >
          从 URL 推文件名。
          
      en: >
          Derive a file name from a URL.
          
---
