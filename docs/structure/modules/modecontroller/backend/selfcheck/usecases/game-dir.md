---
uid: e514c66d
id: modecontroller.backend.selfcheck.usecases.game-dir
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "游戏目录", en: "Game Directory"}
description:
  zh: >
      路径自愈、系统模块被顶替、proxy 原版备份。
      
  en: >
      路径自愈、系统模块被顶替、proxy 原版备份。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.691Z"
fingerprint: 4b9f6be2c4ac6e9b4fa89f05270a501c7cf16bd496a71c2489065d97273f2f84
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/game_dir.py"
    line: 1
    end_line: 235
apis:
  - protocol: rpc
    path: "selfcheck.gamedir.checkgamepath"
    description:
      zh: >
          对外接口 check_game_path
          
      en: >
          Public entry check_game_path
          
  - protocol: rpc
    path: "selfcheck.gamedir.loaderproxies"
    description:
      zh: >
          对外接口 loader_proxies
          
      en: >
          Public entry loader_proxies
          
  - protocol: rpc
    path: "selfcheck.gamedir.checkproxybackups"
    description:
      zh: >
          对外接口 check_proxy_backups
          
      en: >
          Public entry check_proxy_backups
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
