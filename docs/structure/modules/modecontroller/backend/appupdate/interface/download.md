---
uid: e5ece2a8
id: modecontroller.backend.appupdate.interface.download
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "下载", en: "Download"}
description:
  zh: >
      走多线下载器（分块/镜像/续传都在那条链路里），带 sha256。
      
  en: >
      Downloads through the multi-line engine with sha256.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.608Z"
fingerprint: cf7e14bcc2834f7a277a1098149aeb1e20eefb592e486a2f116549528ab846d9
source:
  - path: "endfieldmodcontroller/appupdate/download.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.download.download"
    description:
      zh: >
          下载到目标路径。
          
      en: >
          Download to the target path.
          
---
