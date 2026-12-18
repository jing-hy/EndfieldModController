---
uid: 31103a8f
id: modecontroller.backend.moddl.usecases.download
parent: modecontroller.backend.moddl.usecases
tags: [refactor-v2]
name: {zh: "下载编排（唯一顺序）", en: "Download Orchestration"}
description:
  zh: >
      定落点 → 下载 → 按内容补后缀 → 失败清理；顺序只写在这里。
      
  en: >
      Pick the target, download, fix the suffix from content, clean up on failure; the order lives only here.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.773Z"
fingerprint: 5b590d0b613c89f8adeb54ef1a7455d8bcbc6f2a0addce14cc4ac1a624d7c613
source:
  - path: "endfieldmodcontroller/usecases/moddl/download.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.download.download"
    description:
      zh: >
          唯一编排。
          
      en: >
          The single sequence.
          
---
