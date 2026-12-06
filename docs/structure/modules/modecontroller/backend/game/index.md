---
uid: b1c0b009
id: modecontroller.backend.game
parent: modecontroller.backend
tags: [game, inject]
name: {zh: "游戏目录侧集成", en: "Game-Side Integrations"}
description:
  zh: >
      所有会碰游戏目录的事：把第三方文件备份后移走（可一键还原）、通过 Poser 自带的 deploy.ps1 安装/卸载摆姿插件、注入乳摇物理 dll，以及把 ReShade（底座 dll + addon + preset）接进启动链路。
      
  en: >
      Everything that touches the game folder itself: cleaning third-party files aside with a reversible backup, installing/removing the Poser posing plugin through its own deploy.ps1, injecting the jiggle-physics dll, and glueing ReShade (base dll + addons + preset) into the launch chain.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.880Z"
fingerprint: d89ee4d8e2e47c2709b83f3d6c6d1740f89654d509345b53ff9dfab9493a906b
source:
  - path: "endfieldmodcontroller/game_clean.py"
    line: 1
    end_line: 1298
  - path: "endfieldmodcontroller/poser.py"
    line: 1
    end_line: 695
  - path: "endfieldmodcontroller/secondary_motion.py"
    line: 1
    end_line: 992
---
