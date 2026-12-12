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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.521Z"
fingerprint: 957c2081a361b392a9157c4d2f52aed0e8a84b264382e8c3c1d05718b70b6b8d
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
