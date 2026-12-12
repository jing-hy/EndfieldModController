---
uid: c02a0002
id: modecontroller.backend.download.net.urls
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "地址解析", en: "URL Helpers"}
description:
  zh: >
      从地址里取主机名，并回答「这个地址能不能套镜像前缀」（Release 资产、raw 文件、整仓下载）。
      
  en: >
      Extracts the host and answers whether a URL may be prefixed with a mirror (release assets, raw files, whole-repo downloads).
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.508Z"
fingerprint: 2c273c4e0e8fabed598624e97d81f55bbae4dfd88a7a89bddb8b0a7dc3a49c0d
source:
  - path: "endfieldmodcontroller/net/urls.py"
    line: 1
    end_line: 24
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "主机名单", en: "Host list"}
---
