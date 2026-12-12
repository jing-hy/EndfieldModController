---
uid: 881d8309
id: modecontroller.backend.reshade.usecases.safe-mode
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "安全模式与代理切换", en: "Safe Mode & Proxy Swap"}
description:
  zh: >
      反作弊安全模式：先记原状、停代理、换 d3d12、收编 dll、改全局应用项，再一字不差地还回去。
      
  en: >
      Anti-cheat safe mode: record the original state, park proxies, swap to d3d12, adopt the dll, edit global apps, then put it back exactly.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.568Z"
fingerprint: f95492f9ce43314f0938631661bd2e57245a22e25641b76f117e889ea9a37fc9
source:
  - path: "endfieldmodcontroller/usecases/reshade/safe_mode.py"
    line: 1
    end_line: 367
apis:
  - protocol: rpc
    path: "reshade_integration.safe_mode_active"
    description:
      zh: >
          安全模式现在激活着吗（以及它改了什么）。
          
      en: >
          Is safe mode currently active (and what did it change).
          
  - protocol: rpc
    path: "reshade_integration.swap_dxgi_to_d3d12"
    description:
      zh: >
          把 dxgi.dll 换成 d3d12 代理并能换回来。
          
      en: >
          Swap dxgi.dll for the d3d12 proxy and back, recording the original.
          
  - protocol: rpc
    path: "reshade_integration.disable_global_reshade_for_game"
    description:
      zh: >
          只针对这个游戏停用全局 ReShade 应用项，可逆。
          
      en: >
          Disable the machine-wide ReShade entry for this game only, reversibly.
          
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.deploy
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.ini-rules
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.reshade.usecases.paths
    label: {zh: "导入并使用", en: "Imports and uses"}
---
