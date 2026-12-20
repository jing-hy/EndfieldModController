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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 52211e8bdb1f2f0cd1a6f5a73647b7c41785395f7e911fe9690aeff1bc162138
source:
  - path: "endfieldmodcontroller/dlss5/archives.py"
    line: 1
    end_line: 73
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
