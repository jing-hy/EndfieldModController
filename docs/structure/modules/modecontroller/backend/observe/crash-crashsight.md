---
uid: 5243aa41
id: modecontroller.backend.observe.crash-crashsight
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "CrashSight 记录：区分 reportException 与 uploadCrash（只有后者是真崩溃）。", en: "CrashSight Observations"}
description:
  zh: >
      CrashSight 记录：区分 reportException 与 uploadCrash（只有后者是真崩溃）。
      
  en: >
      Separates reportException from uploadCrash and only counts records from this run.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.510Z"
fingerprint: e70a7cfb63b9ee57ceb1448473f3d32872a923b5978a8383193b1d4e24192c55
source:
  - path: "endfieldmodcontroller/crash/crashsight.py"
    line: 1
    end_line: 85
apis:
  - protocol: rpc
    path: "crash_sight_lines"
    description:
      zh: >
          crash_sight_lines
          
      en: >
          crash_sight_lines
          
  - protocol: rpc
    path: "crash_sight_upload_lines"
    description:
      zh: >
          crash_sight_upload_lines
          
      en: >
          crash_sight_upload_lines
          
---
