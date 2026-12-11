---
uid: ef2e881f
id: modecontroller.backend.observe.crash-diag-files
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "排查素材清单：把「你自己怎么查的」那些文件一次收齐进包。", en: "Diagnosis Material List"}
description:
  zh: >
      排查素材清单：把「你自己怎么查的」那些文件一次收齐进包。
      
  en: >
      Collects exactly the files a diagnosis needs; crash bundle and manual bundle share this one entry.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.359Z"
fingerprint: 474f95e12a98d2c17cfb177892f4c3f4de4a8fa1a584e2193d6185d98422282f
source:
  - path: "endfieldmodcontroller/crash/diag_files.py"
    line: 1
    end_line: 541
apis:
  - protocol: rpc
    path: "collect_diagnosis_files"
    description:
      zh: >
          collect_diagnosis_files
          
      en: >
          collect_diagnosis_files
          
deps:
  - kind: call
    to: modecontroller.backend.observe.crash-bundle-files
    label: {zh: "复用注入文件收集", en: "复用注入文件收集"}
---
