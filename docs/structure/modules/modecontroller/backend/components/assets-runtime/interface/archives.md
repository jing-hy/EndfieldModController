---
uid: 866e549c
id: modecontroller.backend.components.assets-runtime.interface.archives
parent: modecontroller.backend.components.assets-runtime.interface
tags: [issue30, assets]
name: {zh: "资产包原语", en: "Fetch"}
description:
  zh: >
      zip 资产包的两个判据都只在"动手"这一侧：解包只接受 assets/ 下的条目并拒绝 .. 穿越；逐条校验只核对"清单列出的每个文件/每一卷到底在不在包里"。要不要导入由用例层决定。
      
  en: >
      Both zip judgements live on the doing side: extraction only accepts entries under assets/ and rejects traversal; the entry-by-entry check only verifies that every declared file or volume is actually present. Whether to import is decided by the use case.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.478Z"
fingerprint: e0d9bbf1afca257dfe18b7104b45c2c7268fb79bfa7f253e79397579efc560ab
source:
  - path: "endfieldmodcontroller/assets/archives.py"
    line: 1
    end_line: 100
apis:
  - protocol: rpc
    path: "extract_bundle"
    description:
      zh: >
          按 assets/ 过滤后安全解包，返回写出文件数
          
      en: >
          Safely extracts only assets/ entries and returns the number written
          
  - protocol: rpc
    path: "inspect_assets_zip"
    description:
      zh: >
          逐条核对清单与分卷是否齐全（只读）
          
      en: >
          Verifies manifest entries and volumes are complete (read-only)
          
  - protocol: rpc
    path: "member_names"
    description:
      zh: >
          列出 zip 内的文件成员
          
      en: >
          Lists file members inside the zip
          
  - protocol: rpc
    path: "copy_member"
    description:
      zh: >
          分块取出单个成员到目标文件
          
      en: >
          Streams one member out to a destination file
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
