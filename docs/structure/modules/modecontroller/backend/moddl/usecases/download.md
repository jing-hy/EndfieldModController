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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
