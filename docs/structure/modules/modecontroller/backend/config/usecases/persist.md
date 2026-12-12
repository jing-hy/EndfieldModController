---
uid: 7d64e8e9
id: modecontroller.backend.config.usecases.persist
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "配置保存语义", en: "Config Save Semantics"}
description:
  zh: >
      原子写 + 失败只记不抛：配置目录只读（程序装在 Program Files）不该让程序起不来；反过来，没给路径又没加载过时必须显式报错，不许存了却不知道存到哪、静默丢配置。落盘成功顺手清脏标记。
      
  en: >
      Atomic write, and failures are recorded rather than raised: a read-only config folder must not stop the program. Conversely, saving without a path and without a load must raise, so a silently lost save is impossible. A successful write clears the dirty flag.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.488Z"
fingerprint: 9f46b31a28a2f196b570c0123c7b552727f8685394aad50f6755540a34e98ff0
source:
  - path: "endfieldmodcontroller/usecases/config/persist.py"
    line: 1
    end_line: 58
apis:
  - protocol: rpc
    path: "config.usecases.persist:save"
    description:
      zh: >
          保存并清脏标记
          
      en: >
          Save and clear the dirty flag
          
  - protocol: rpc
    path: "config.usecases.persist:safe_save"
    description:
      zh: >
          保存失败只记不抛
          
      en: >
          Save, swallowing failures
          
deps:
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "经端口写盘", en: "Writes via ports"}
---
