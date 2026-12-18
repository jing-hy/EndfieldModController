---
uid: 4d4546cb
id: modecontroller.backend.eff.facade
parent: modecontroller.backend.eff
tags: [eff-integration]
name: {zh: "EFF 门面与组合根", en: "EFF Facade"}
description:
  zh: >
      组合根注入适配器端口并对外导出 EFF 能力。
      
  en: >
      Composition root injecting adapter ports and exporting EFF facade functions.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.751Z"
fingerprint: 7a7933de25b2c504aa10e9c63ed6416772dd30080b33b42bb2725aa77021aab7
source:
  - path: "endfieldmodcontroller/eff.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.facade.status"
    description:
      zh: >
          查询 EFF 当前状态
          
      en: >
          Get EFF status
          
  - protocol: rpc
    path: "eff.facade.ensure_injection"
    description:
      zh: >
          部署 EFF 到游戏 plugin 目录
          
      en: >
          Deploy EFF to game plugin directory
          
  - protocol: rpc
    path: "eff.facade.set_enabled"
    description:
      zh: >
          可逆启停 EFF
          
      en: >
          Reversibly enable/disable EFF
          
---
