---
uid: 5b9e8c1f
id: modecontroller.backend.componentupdate.interface.download
parent: modecontroller.backend.componentupdate.interface
tags: [refactor-v2]
name: {zh: "下载与下载缓存", en: "Download and Cache"}
description:
  zh: >
      按 URL 复用下载缓存（同一 URL 命中就不重下），底层走多线下载器。
      
  en: >
      Reuse the download cache per URL; the multi-line engine does the actual transfer.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.504Z"
fingerprint: f012450dc5eff13a190ce5ba01112d1d68599cf0133d38f715a1c80bfba9be72
source:
  - path: "endfieldmodcontroller/componentupdate/download.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.download.download_file"
    description:
      zh: >
          下载一个文件。
          
      en: >
          Download one file.
          
---
