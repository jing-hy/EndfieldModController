---
uid: 31103a8f
id: modecontroller.backend.moddl.usecases.download
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "下载编排（唯一顺序）", en: "Download Orchestration"}
description:
  zh: >
      定落点 → 下载 → 按内容补后缀 → 失败清理；顺序只写在这里。
      
  en: >
      Pick the target, download, fix the suffix from content, clean up on failure; the order lives only here.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.551Z"
fingerprint: 6c8eba0c29712251815d7b7ea808feb2a1d9288b4d985ac56f90090c1a9b864d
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
