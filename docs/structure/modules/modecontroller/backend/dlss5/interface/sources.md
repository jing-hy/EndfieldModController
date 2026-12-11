---
uid: d1a50105
id: modecontroller.backend.dlss5.interface.sources
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "离线优先与下载通道", en: "Offline-first Sources"}
description:
  zh: >
      先看离线依赖包有没有该组件，再决定走哪条下载通道（带缓存的 / 带下载报告的）；两条语义不同，不能合并。
      
  en: >
      Checks the offline bundle first, then picks one of two download channels (cached vs report-returning). The two are not interchangeable.
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.705Z"
fingerprint: ba71dcb5d2899d2109912e4d92862c46e9e000a0556252d2a9f1721641a44d91
source:
  - path: "endfieldmodcontroller/dlss5/sources.py"
    line: 1
    end_line: 29
apis:
  - protocol: rpc
    path: "fetch_to"
    description:
      zh: >
          带缓存的下载通道（失败抛 OSError）。
          
      en: >
          Cached download channel; raises OSError on failure.
          
  - protocol: rpc
    path: "download_with_report"
    description:
      zh: >
          返回下载报告的通道（大文件）。
          
      en: >
          Download channel that returns a report, for large files.
          
deps:
  - kind: call
    to: modecontroller.backend.download
    label: {zh: "下载器", en: "Downloader"}
  - kind: call
    to: modecontroller.backend.components.offline-deps
    label: {zh: "离线包索引", en: "Offline index"}
  - kind: call
    to: modecontroller.backend.upkeep.component-updates
    label: {zh: "下载与缓存", en: "Download and cache"}
---
