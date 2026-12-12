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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.504Z"
fingerprint: 043b87fa67fb1bc4526ed1d5e9ba740421338af7f257b02a9e6f6b54b995e958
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
