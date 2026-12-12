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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
