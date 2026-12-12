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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.534Z"
fingerprint: 40d9380cc12efb2f15466e0e51c3a9b8c207f9c505c06de6d7dcd2d521299283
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
