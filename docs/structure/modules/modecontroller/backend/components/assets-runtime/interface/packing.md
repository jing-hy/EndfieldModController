---
uid: ef826fda
id: modecontroller.backend.components.assets-runtime.interface.packing
parent: modecontroller.backend.components.assets-runtime.interface
tags: [issue30, assets]
name: {zh: "资产载荷", en: "Stream"}
description:
  zh: >
      把 .xz 分卷安全地变成一个文件：流式解压（不把 165 MB 读进内存）、写到同目录唯一暂存、比对大小与 sha256 通过后原子替换；另含磁盘余量预检、裸 dll 复制与按目标取锁的并发原语。
      
  en: >
      Turns .xz volumes into one file safely: streaming decompression (never loading 165 MB), a unique same-directory staging file, size and sha256 verification before an atomic replace; plus disk-space preflight, plain-dll copy, and a per-target lock primitive.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.322Z"
fingerprint: 1bf7da409d33d5d1d0335dc3d2444658b0108ad57c73a8938fec2faeea34a789
source:
  - path: "endfieldmodcontroller/assets/packing.py"
    line: 1
    end_line: 218
apis:
  - protocol: rpc
    path: "ensure_file"
    description:
      zh: >
          确保目标文件在位（缺失/损坏时从内置分卷展开）
          
      en: >
          Ensures the target file is in place, expanding from bundled volumes when missing or damaged
          
  - protocol: rpc
    path: "decompress_parts"
    description:
      zh: >
          按序拼接分卷并流式解压
          
      en: >
          Concatenates volumes in order and streams the decompression
          
  - protocol: rpc
    path: "staging_path"
    description:
      zh: >
          生成与目标同目录、每次唯一的暂存路径
          
      en: >
          Builds a unique same-directory staging path per call
          
  - protocol: rpc
    path: "copy_plain_dll"
    description:
      zh: >
          把裸 dll 复制成目标名（旧的先备份）
          
      en: >
          Copies a plain dll to the target name, backing up the old one
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.digest
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.models
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
---
