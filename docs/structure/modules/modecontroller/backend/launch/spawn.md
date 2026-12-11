---
uid: 5fd54660
id: modecontroller.backend.launch.spawn
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "拉起与提权", en: "Spawn & Elevation"}
description:
  zh: >
      拉起子进程与提权（UAC），以及传给子进程的最小环境白名单。
      
  en: >
      Spawn child processes with UAC elevation and a minimal environment.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.504Z"
fingerprint: 8df74345c6b9637144a6a51e1ca55559150bb98e2818bc98ea0c08db92c099ac
source:
  - path: "endfieldmodcontroller/launch/spawn.py"
    line: 1
    end_line: 132
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
