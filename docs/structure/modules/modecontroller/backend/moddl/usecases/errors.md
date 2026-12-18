---
uid: 1f1c7eb9
id: modecontroller.backend.moddl.usecases.errors
parent: modecontroller.backend.moddl.usecases
tags: [refactor-v2]
name: {zh: "慢网判据", en: "Slow-network Verdict"}
description:
  zh: >
      这条失败算不算「网太慢/连不上」（前端据此提示开代理）。
      
  en: >
      Whether a failure means a slow or unreachable network, which the UI turns into a proxy hint.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.774Z"
fingerprint: 0d1016753f89dddbfb73d5c910a09124596bdf9ddb211163738fe4590357acae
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
