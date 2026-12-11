---
uid: 646b18d6
id: modecontroller.backend.baseline.interface.snapshot
parent: modecontroller.backend.baseline.interface
tags: [baseline]
name: {zh: "随包快照读取", en: "Bundled Snapshot"}
description:
  zh: >
      读随包里那份候选文件官方结论快照（没有/读不出时退回只按基线判定）。
      
  en: >
      读随包里那份候选文件官方结论快照（没有/读不出时退回只按基线判定）。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.318Z"
fingerprint: bdbf5482d18ff2e7689c2510be37f7de42fa5bf1d08cbdc9d54228a4b8452da9
source:
  - path: "endfieldmodcontroller/baseline/snapshot.py"
apis:
  - protocol: rpc
    path: "baseline.snapshot.read"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.interface.constants
    label: {zh: "调用", en: "Calls"}
---
