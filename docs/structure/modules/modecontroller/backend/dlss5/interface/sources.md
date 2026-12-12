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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.522Z"
fingerprint: 587a7b77f3e15718432abd67a218090a7c25e38c470048d8f4016c93af9be1b8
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
    to: modecontroller.backend.componentupdate.facade
    label: {zh: "下载与缓存", en: "Download and cache"}
---
