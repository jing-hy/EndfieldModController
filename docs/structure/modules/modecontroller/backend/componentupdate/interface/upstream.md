---
uid: e43f81cc
id: modecontroller.backend.componentupdate.interface.upstream
parent: modecontroller.backend.componentupdate.interface
tags: [refactor-v2]
name: {zh: "上游版本查询", en: "Upstream Version Lookups"}
description:
  zh: >
      各组件各自的通道（GitHub release / reshade.me / GameBanana）。
      
  en: >
      Each component's own channel (GitHub releases, reshade.me, GameBanana).
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.656Z"
fingerprint: c1df397f112a898395e27c70be5035df1c063f9b6fcb984a223611b1a01fc216
source:
  - path: "endfieldmodcontroller/componentupdate/upstream.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.upstream.latest_version"
    description:
      zh: >
          查上游最新版。
          
      en: >
          Look up the latest upstream version.
          
---
