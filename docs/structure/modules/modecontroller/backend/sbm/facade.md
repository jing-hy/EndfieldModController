---
uid: 07a88131
id: modecontroller.backend.sbm.facade
parent: modecontroller.backend.sbm
tags: [refactor-v2]
name: {zh: "乳摇门面与组合根", en: "SBm Facade"}
description:
  zh: >
      只做 re-export 与注入；旧公开名（含打桩点 _assets_root / _tool_dir / _download_official）全部保留。
      
  en: >
      Re-exports and injection only; every legacy public name (including the _assets_root / _tool_dir / _download_official stub points) is kept.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.684Z"
fingerprint: d868c3120074909219b1c07e2e3166f88f0ed53d7165705f10a426e2d3cff40c
source:
  - path: "endfieldmodcontroller/secondary_motion.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.facade.status"
    description:
      zh: >
          乳摇状态（injected = 本次已注入）。
          
      en: >
          Plugin status; injected means injected this session.
          
  - protocol: rpc
    path: "sbm.facade.ensure_injection"
    description:
      zh: >
          唯一部署入口。
          
      en: >
          The single deploy entry.
          
  - protocol: rpc
    path: "sbm.facade.start_injection"
    description:
      zh: >
          拉起 XXMI 之后后台等待并注入。
          
      en: >
          Wait for the game and inject after XXMI starts.
          
---
