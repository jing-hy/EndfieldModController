---
uid: c02a0010
id: modecontroller.backend.download.net.files
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "磁盘原语", en: "Disk Primitives"}
description:
  zh: >
      建目标目录、工作文件与目标文件互相搬家、哈希、原子落位、删残留、查大小。
      
  en: >
      Creates the target directory, moves between work and target files, hashes, places atomically, removes remnants and reads sizes.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.728Z"
fingerprint: 9abf0501e8316bf40f9702e29a2e748aa1642195d1828b3d457e55384c5d9cbf
source:
  - path: "endfieldmodcontroller/net/files.py"
    line: 1
    end_line: 82
apis:
  - protocol: rpc
    path: "net.files.sha256_file"
    description:
      zh: >
          对外保留这个入口（多处调用它），实现统一在 fsutil。
          
      en: >
          Public entry sha256_file of Disk Primitives.
          
  - protocol: rpc
    path: "net.files.norm_sha256"
    description:
      zh: >
          把 ``sha256:xxxx`` / 大小写混杂的期望值规范成纯小写十六进制。
          
      en: >
          Public entry norm_sha256 of Disk Primitives.
          
  - protocol: rpc
    path: "net.files.prepare_target"
    description:
      zh: >
          建好目标文件的父目录（不存在就建），返回目标路径。
          
      en: >
          Public entry prepare_target of Disk Primitives.
          
  - protocol: rpc
    path: "net.files.work_path"
    description:
      zh: >
          工作文件：所有下载都写它，**成功后才落位**到目标路径。
          
      en: >
          Public entry work_path of Disk Primitives.
          
  - protocol: rpc
    path: "net.files.adopt_existing"
    description:
      zh: >
          把已存在的目标文件（与它的分块记录）搬成工作文件，别丢已下的数据。
          
      en: >
          Public entry adopt_existing of Disk Primitives.
          
  - protocol: rpc
    path: "net.files.stat_size"
    description:
      zh: >
          文件大小；读不到（不存在 / 无权限）就是 0。
          
      en: >
          Public entry stat_size of Disk Primitives.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.parts
    label: {zh: "续传产物", en: "Resume artefacts"}
---
