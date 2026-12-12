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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.834Z"
fingerprint: 1eed5f900ec0ba6072950fb7140d2d79848a443f1e1607f693c0f3247e9de89d
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/game_dir.py"
    line: 1
    end_line: 110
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
