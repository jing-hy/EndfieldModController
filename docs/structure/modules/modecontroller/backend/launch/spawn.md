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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.754Z"
fingerprint: 1c6473afc51a0604557b6b83332bfff703479cee41977101fdddce644dbfe825
source:
  - path: "endfieldmodcontroller/launch/spawn.py"
    line: 1
    end_line: 129
apis:
  - protocol: file
    path: "spawn"
    description:
      zh: >
          纯数据/配置：拉起与提权；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Spawn & Elevation); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
