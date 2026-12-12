---
uid: 45b960ae
id: modecontroller.backend.moddl.usecases.formats
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "可解压判定", en: "Extractability Verdict"}
description:
  zh: >
      能否自动解压、按内容补后缀的判据。
      
  en: >
      Whether an archive can be imported automatically and how to fix its suffix.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/usecases/moddl/formats.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.formats.is_extractable"
    description:
      zh: >
          能否自动解压。
          
      en: >
          Whether it is extractable.
          
---
