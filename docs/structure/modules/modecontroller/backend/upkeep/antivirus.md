---
uid: 6ab2f0c4
id: modecontroller.backend.upkeep.antivirus
parent: modecontroller.backend.upkeep
name: {zh: "杀软协同", en: "Antivirus Cooperation"}
description:
  zh: >
      与 Windows Defender 打交道：查它隔离了哪个文件、把该放过的目录加进白名单，并可从隔离区恢复。只处理 Defender —— 360/火绒没有通用命令行排除接口。
      
  en: >
      Works with Windows Defender: reports which file it quarantined, adds the right folders to exclusions, and restores from quarantine. Defender only; other AVs expose no scriptable exclusion API.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.255Z"
fingerprint: 905480dec0b14d886b67e78720e6a1749b412de2c01c9c77d8cfbc1de8d8b280
source:
  - path: "endfieldmodcontroller/antivirus.py"
    line: 1
    end_line: 325
apis:
  - protocol: rpc
    path: "status"
    description:
      zh: >
          当前杀软排除状态
          
      en: >
          Current exclusion status
          
  - protocol: rpc
    path: "apply_exclusions"
    description:
      zh: >
          把目标目录加进白名单
          
      en: >
          Add target folders to exclusions
          
  - protocol: rpc
    path: "recent_detections"
    description:
      zh: >
          列出最近的隔离记录
          
      en: >
          List recent quarantine detections
          
  - protocol: rpc
    path: "restore"
    description:
      zh: >
          从隔离区恢复文件
          
      en: >
          Restore a quarantined file
          
  - protocol: rpc
    path: "scan_once"
    description:
      zh: >
          扫描一次并缓存结果
          
      en: >
          Run one scan and cache it
          
  - protocol: rpc
    path: "targets"
    description:
      zh: >
          需要放过的目录清单
          
      en: >
          Folders that must be excluded
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
---
