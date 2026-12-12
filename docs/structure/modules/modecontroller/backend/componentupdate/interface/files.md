---
uid: 11950aa7
id: modecontroller.backend.componentupdate.interface.files
parent: modecontroller.backend.componentupdate.interface
tags: [refactor-v2]
name: {zh: "备份与替换", en: "Backup and Replace"}
description:
  zh: >
      先备份旧文件、再原子替换；并读取各组件本机版本（含 DLSS 运行库变体）。
      
  en: >
      Back up the old file then replace atomically; also read local component versions, including the DLSS runtime variant.
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.862Z"
fingerprint: b35ba47745c9f6c0cd0a922ea485533850bb5ca49c7989e0b981ab20e957b37a
source:
  - path: "endfieldmodcontroller/componentupdate/files.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.files.sbm_local_version"
    description:
      zh: >
          乳摇本机版本。
          
      en: >
          Local SBM version.
          
  - protocol: rpc
    path: "componentupdate.files.xxmi_versions"
    description:
      zh: >
          XXMI 各包版本。
          
      en: >
          XXMI package versions.
          
---
