---
uid: 7a68e6ba
id: modecontroller.backend.reshade.interface.download
parent: modecontroller.backend.reshade.interface
tags: [reshade]
name: {zh: "官方安装包下载与解包", en: "Official Installer Download"}
description:
  zh: >
      下载 ReShade 官方安装器，用标准库 zipfile 直接取出 ReShade64.dll；7z 只作老版本兜底。
      
  en: >
      Downloads the official ReShade installer and pulls ReShade64.dll out with the standard-library zipfile; 7z is only a fallback for old builds.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.375Z"
fingerprint: 82cda39ef994dbb62697856284e043c03f4689c4605537f2ab932c7cc40e355b
source:
  - path: "endfieldmodcontroller/reshade/download.py"
    line: 1
    end_line: 140
apis:
  - protocol: rpc
    path: "reshade.download_reshade"
    description:
      zh: >
          按需下载官方 ReShade 安装包并铺出 d3d12.dll。
          
      en: >
          Download the official ReShade installer and lay out d3d12.dll on request.
          
deps:
  - kind: call
    to: modecontroller.backend.components
    label: {zh: "调用其函数", en: "Calls its functions"}
---
