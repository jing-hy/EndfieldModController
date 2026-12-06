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
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.229Z"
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
