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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.624Z"
fingerprint: c7ad0cd586c6d499559b8edd6621e1dcbeae8aceea03bebde1519fc6621b02f9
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
