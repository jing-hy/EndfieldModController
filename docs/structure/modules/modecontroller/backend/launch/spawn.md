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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.523Z"
fingerprint: 1c6473afc51a0604557b6b83332bfff703479cee41977101fdddce644dbfe825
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
