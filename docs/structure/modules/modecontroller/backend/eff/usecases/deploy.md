---
uid: 31a676da
id: modecontroller.backend.eff.usecases.deploy
parent: modecontroller.backend.eff.usecases
tags: [eff-integration]
name: {zh: "EFF 部署用例", en: "EFF Deploy Usecase"}
description:
  zh: >
      将 eff.dll 与附属文件部署到游戏 plugin 目录，保留用户 eff.ini。
      
  en: >
      Deploy eff.dll and runtime files to game plugin folder while preserving user eff.ini.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.283Z"
fingerprint: 01578daa0149d017fb6a5add3c758402da42535a7da926d0d6b3f0f67d576967
source:
  - path: "endfieldmodcontroller/usecases/eff/deploy.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.deploy.ensure_injection"
    description:
      zh: >
          执行 EFF 部署与备份
          
      en: >
          Run EFF deployment and backup
          
---
