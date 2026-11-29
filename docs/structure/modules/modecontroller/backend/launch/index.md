---
uid: b1c0b005
id: modecontroller.backend.launch
parent: modecontroller.backend
tags: [launch]
name: {zh: "一键启动", en: "One-Click Launch"}
description:
  zh: >
      一键启动：收编手动放的 Mod、重做中转、维护 XXMI 注入库、改写 XXMI Launcher Config.json、确保签名密钥在位、补齐缺失依赖、清理残留进程、拉起 XXMI Launcher（默认开窗口由用户点 Start，可用设置项改为 --nogui 直启），并在之后跟踪游戏进程。
      
  en: >
      One-click launch: adopt manual mods, re-stage, maintain the XXMI injection library, rewrite XXMI Launcher Config.json, make sure the XXMI signing key exists, install missing dependencies, kill leftovers, start XXMI Launcher (window by default, with an opt-in --nogui mode), and track the game process afterwards.
      
revision: 254deb2eeb2758ff03ba62e6dc6c8e5f0a3ec624
updated_at: "2026-11-29T10:29:22.457Z"
fingerprint: 950e7bc1a0bfa071eb37ae1ed9e511d07b505ad125716265c8fe2c5326bfbf8e
source:
  - path: "endfieldmodcontroller/launcher.py"
deps:
  - kind: call
    to: modecontroller.backend.activation
    label: {zh: "启动前先做中转", en: "Stages before launching"}
---
