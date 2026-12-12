---
uid: aa02dbd6
id: modecontroller.backend.sbm.interface.state
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "状态文件读取", en: "State File Readers"}
description:
  zh: >
      插件运行时状态、插件日志尾部、version.txt、工具包版本（外部程序写的 JSON 一律容错读）。
      
  en: >
      Plugin runtime status, log tail, version.txt and tool-pack version; JSON written by other programs is read tolerantly.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.822Z"
fingerprint: b51cc72dea053f69b83c813f8450cbdf6c31ef504105ba06d9eec8b2dc270098
source:
  - path: "endfieldmodcontroller/sbm/state.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.state.read_json"
    description:
      zh: >
          容错读取 JSON。
          
      en: >
          Read JSON tolerantly.
          
  - protocol: rpc
    path: "sbm.state.log_tail"
    description:
      zh: >
          插件日志尾部。
          
      en: >
          Tail of the plugin log.
          
---
