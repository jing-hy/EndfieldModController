---
uid: a31c9b75
id: modecontroller.backend.componentupdate.interface.archives
parent: modecontroller.backend.componentupdate.interface
tags: [refactor-v2]
name: {zh: "安装器解包", en: "Installer Unpacking"}
description:
  zh: >
      官方安装器优先按标准 zip 读，7z 只作兜底。
      
  en: >
      Official installers are read as plain zip first; 7z is only a fallback.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.482Z"
fingerprint: 86ac64585aec3c36df7173f3453cae9b8ec07ce8192edce5e387192d5e84430d
source:
  - path: "endfieldmodcontroller/componentupdate/archives.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.archives.read_zip_member"
    description:
      zh: >
          从 zip 里读一个成员。
          
      en: >
          Read one zip member.
          
---
