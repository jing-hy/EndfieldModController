---
uid: d1a50103
id: modecontroller.backend.dlss5.interface.archives
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "压缩包解包", en: "Archive Extraction"}
description:
  zh: >
      按文件名（不是固定路径）找成员、读成员、分块解出；上游包结构随版本变，名称匹配是刻意的。
      
  en: >
      Finds members by file name rather than fixed paths, reads them, and streams large ones out. Upstream layouts drift, so name matching is deliberate.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.721Z"
fingerprint: d7b272be0fe796429edef002d414a52412f64bbb0ec0198e603c767fc66126d4
source:
  - path: "endfieldmodcontroller/dlss5/archives.py"
    line: 1
    end_line: 52
apis:
  - protocol: rpc
    path: "members_by_basename"
    description:
      zh: >
          按文件名在压缩包里找成员。
          
      en: >
          Finds archive members by file name.
          
  - protocol: rpc
    path: "read_member"
    description:
      zh: >
          读出成员内容。
          
      en: >
          Reads one member's bytes.
          
  - protocol: rpc
    path: "extract_member"
    description:
      zh: >
          分块把成员解到目标路径。
          
      en: >
          Streams one member out to a path.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "异常", en: "Errors"}
---
