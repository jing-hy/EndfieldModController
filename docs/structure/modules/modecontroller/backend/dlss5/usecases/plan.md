---
uid: d1a50109
id: modecontroller.backend.dlss5.usecases.plan
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "资产挑选与版本比较", en: "Asset Picking and Version Compare"}
description:
  zh: >
      纯函数：从 release 里挑最新稳定资产、版本谁新、包里是否含本机架构；版本口径全项目一套。
      
  en: >
      Pure functions: pick the newest stable asset from a release, compare versions, decide whether a DLL carries the local architecture. One version policy project-wide.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.725Z"
fingerprint: 4d18425cd7b6433e9e0cc98b6bfc5ffca66f58528c13cc6daba84fafb5e09855
source:
  - path: "endfieldmodcontroller/usecases/dlss5/plan.py"
    line: 1
    end_line: 53
apis:
  - protocol: rpc
    path: "pick_asset"
    description:
      zh: >
          从 release 里挑最新稳定资产。
          
      en: >
          Picks the newest stable asset from a release.
          
  - protocol: rpc
    path: "up_to_date"
    description:
      zh: >
          已装版本是否不低于最新。
          
      en: >
          Whether the installed version is at least the latest.
          
  - protocol: rpc
    path: "has_architecture"
    description:
      zh: >
          包里是否含本机架构。
          
      en: >
          Whether the file carries the local architecture.
          
---
