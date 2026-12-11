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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.715Z"
fingerprint: b45a04c6ca9823df0520ef2001870ccadd02d4e00b835ad0f0b130dd5ec415a1
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 1
    end_line: 267
deps:
  - kind: reference
    to: modecontroller.backend.launch.errors
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.state
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.fs
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.procs
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.spawn
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.signing
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.addons
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.reshade-runtime
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.efmi-layout
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.efmi-globals
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.importers
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.xxmi-config
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.safe-mode
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.launch.sequence
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.activation
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.library.usecases.scan
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.library.usecases.launchcmd
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.components.install
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.components.builtin
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.config.edition
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.selfcheck.integrity
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.reshade.facade
    label: {zh: "门面重导出", en: "Re-export by facade"}
  - kind: reference
    to: modecontroller.backend.game.dll-injector
    label: {zh: "门面重导出", en: "Re-export by facade"}
---
