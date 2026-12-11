---
uid: 6fb5dff6
id: modecontroller.backend.observe.crash-dlss5
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "DLSS5 插件自己写的崩溃记录（它就在进程里，带 faulting module）。", en: "DLSS5 Record & Injection Snapshot"}
description:
  zh: >
      DLSS5 插件自己写的崩溃记录（它就在进程里，带 faulting module）。；注入快照：游戏目录 dll、XXMI 注入库、乳摇状态，以及最近的注入记录。
      
  en: >
      The plug-in's own CRASH RECORDED entries plus the injection snapshot at crash time.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.511Z"
fingerprint: bcdd1c92251bf9d8934fa1826cea5dc9b9a56b675e66298bb8b6e0f573be4a16
source:
  - path: "endfieldmodcontroller/crash/dlss5_record.py"
    line: 1
    end_line: 75
  - path: "endfieldmodcontroller/crash/snapshot.py"
    line: 1
    end_line: 59
apis:
  - protocol: rpc
    path: "dlss5_crash_record"
    description:
      zh: >
          dlss5_crash_record
          
      en: >
          dlss5_crash_record
          
  - protocol: rpc
    path: "snapshot_injections"
    description:
      zh: >
          snapshot_injections
          
      en: >
          snapshot_injections
          
---
