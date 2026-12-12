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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.645Z"
fingerprint: 8f022817e6ce0b8355f7cddbbcb2c8806ca3ce6ef7b160ddc1bc0d8fb353208e
source:
  - path: "endfieldmodcontroller/net/files.py"
    line: 1
    end_line: 82
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.parts
    label: {zh: "续传产物", en: "Resume artefacts"}
---
