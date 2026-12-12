---
uid: 855a159b
id: modecontroller.backend.appupdate.interface.script
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "更新脚本", en: "Update Script"}
description:
  zh: >
      VBS 模板（纯 ASCII、无 BOM）与落盘：等退出 → 写副本 → 改名替换 → 失败回滚 → 起新版 → 清理。
      
  en: >
      The VBS template (pure ASCII, no BOM) and writing it: wait, copy, rename, roll back on failure, start, clean up.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.609Z"
fingerprint: 035d466af7ae1203e1f89ca7a54b65521b5caf2a6be07f35a14d3cb127a424dd
source:
  - path: "endfieldmodcontroller/appupdate/script.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.script.write_script"
    description:
      zh: >
          把更新脚本落盘。
          
      en: >
          Write the update script.
          
---
