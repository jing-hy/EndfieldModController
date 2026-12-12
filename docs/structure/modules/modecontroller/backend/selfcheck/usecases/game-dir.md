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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.561Z"
fingerprint: e7582c40474f65c11a304811f22d4d8095dd763f18c4609028e46a79e0b15ab6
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
