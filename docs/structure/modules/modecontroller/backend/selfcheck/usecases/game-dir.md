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
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:44:42.133Z"
fingerprint: 11d64e29f0479609181ac1da111c99f2fd7a0b05ef0ede162c3a8430babdc2d8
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
