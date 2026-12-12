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
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.862Z"
fingerprint: a211634b20051d3685eb72c5a3b9d0b9f719426589c508bf34284fb1811da590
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
