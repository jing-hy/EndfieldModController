---
uid: 4f90d09d
id: modecontroller.backend.deps.interface.manifest
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "清单读取", en: "Manifest Reading"}
description:
  zh: >
      清单 JSON → 原始字典（容错，读不动就空）。
      
  en: >
      Manifest JSON into a raw dict, tolerating read failures.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.492Z"
fingerprint: 265610b0ecb8059e9f50360971e7779249426086ae35edbad1e3e32ced0e5e46
source:
  - path: "endfieldmodcontroller/deps/manifest.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.manifest.load_manifest"
    description:
      zh: >
          读清单。
          
      en: >
          Load the manifest.
          
---
