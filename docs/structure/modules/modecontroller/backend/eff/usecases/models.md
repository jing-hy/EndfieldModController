---
uid: 0fb0cc78
id: modecontroller.backend.eff.usecases.models
parent: modecontroller.backend.eff.usecases
tags: [eff-integration]
name: {zh: "EFF 状态判定", en: "EFF Status Models"}
description:
  zh: >
      纯判断 EFF 安装包与游戏目录状态及版本号。
      
  en: >
      Pure judgment for EFF pack/game status and installed version.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.284Z"
fingerprint: 8bce47de950879598c590a861b72ec2ddd57ba74e202e69f94c2c525fc9f73bd
source:
  - path: "endfieldmodcontroller/usecases/eff/models.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.models.build_status"
    description:
      zh: >
          构造 EFF 状态报告
          
      en: >
          Build EFF status payload
          
---
