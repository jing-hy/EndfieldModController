---
uid: b3d9e451
id: modecontroller.backend.components.fastnet-usecases
parent: modecontroller.backend.components
tags: [download]
name: {zh: "多线下载器用例层（usecases/net/）", en: "Multi-Line Downloader Use Cases"}
description:
  zh: >
      只负责「要不要做、做什么」：轮哪条线路（resolve_lines）、一条线路上怎么下（attempt）、并发门禁（gate）、假包判定（payload）、进程内状态。端口自己声明，组合根注入。
      
  en: >
      The what-to-do layer: line ordering, per-line attempt sequence, parallel gating, payload validation and in-process state. Declares its own ports.
      
revision: b732a95e4805b350f868e1b6742c4ce84140917e
updated_at: "2026-12-06T13:49:38.180Z"
fingerprint: c716143b7300cc1584c2cf1921d414759efff9345ae58cb4f6ca56628acbae27
source:
  - path: "endfieldmodcontroller/usecases/net/__init__.py"
    line: 1
    end_line: 6
  - path: "endfieldmodcontroller/usecases/net/attempt.py"
    line: 1
    end_line: 367
  - path: "endfieldmodcontroller/usecases/net/fetch.py"
    line: 1
    end_line: 67
  - path: "endfieldmodcontroller/usecases/net/gate.py"
    line: 1
    end_line: 111
  - path: "endfieldmodcontroller/usecases/net/lines.py"
    line: 1
    end_line: 192
  - path: "endfieldmodcontroller/usecases/net/log.py"
    line: 1
    end_line: 14
  - path: "endfieldmodcontroller/usecases/net/payload.py"
    line: 1
    end_line: 41
  - path: "endfieldmodcontroller/usecases/net/ports.py"
    line: 1
    end_line: 152
  - path: "endfieldmodcontroller/usecases/net/settle.py"
    line: 1
    end_line: 29
  - path: "endfieldmodcontroller/usecases/net/state.py"
    line: 1
    end_line: 154
  - path: "endfieldmodcontroller/usecases/net/transfer.py"
    line: 1
    end_line: 242
apis: []
---
