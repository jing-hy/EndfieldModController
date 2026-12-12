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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
