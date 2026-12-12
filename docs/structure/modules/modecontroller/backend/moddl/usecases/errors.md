---
uid: 1f1c7eb9
id: modecontroller.backend.moddl.usecases.errors
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "慢网判据", en: "Slow-network Verdict"}
description:
  zh: >
      这条失败算不算「网太慢/连不上」（前端据此提示开代理）。
      
  en: >
      Whether a failure means a slow or unreachable network, which the UI turns into a proxy hint.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.534Z"
fingerprint: b4348e95eb10744a581e8d33e948e3af10542dd1ad5a03bba9e92e50333a646b
source:
  - path: "endfieldmodcontroller/usecases/moddl/errors.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.errors.looks_like_slow"
    description:
      zh: >
          慢网判据。
          
      en: >
          Slow-network verdict.
          
---
