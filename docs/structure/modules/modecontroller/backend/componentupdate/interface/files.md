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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.680Z"
fingerprint: 6e9c22960f16ac5843270fceb4939b1f8cef26ce7281570925820bde7e7ddbd3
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
