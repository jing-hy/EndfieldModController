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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.732Z"
fingerprint: ca8518d2c8403ded6204cb28555e48a29dff3009ccfe05910321ce0e034a5eb0
source:
  - path: "endfieldmodcontroller/net/urls.py"
    line: 1
    end_line: 24
apis:
  - protocol: file
    path: "urls"
    description:
      zh: >
          纯数据/配置：地址解析；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (URL Helpers); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "主机名单", en: "Host list"}
---
