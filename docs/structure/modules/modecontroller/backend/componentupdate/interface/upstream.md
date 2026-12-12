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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.625Z"
fingerprint: 2124fc3f45fb731f4d781007dc313b7e59c07943d9d4bbd74a9758ebee654b28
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
