---
uid: b1d0d007
id: modecontroller.backend.launch.migoto-runtime
parent: modecontroller.backend.launch
tags: [loader]
name: {zh: "loader 运行时", en: "Loader Runtime"}
description:
  zh: >
      真正干注入的 loader：把运行时摆到游戏旁边、告诉 d3dx 用哪个 loader 目标、拉起多开 loader exe —— 含识别并迁移旧的框架布局。
      
  en: >
      The loader that actually injects: assemble the runtime beside the game, tell d3dx which loader target to use, and start the multi-loader exe — including detecting and migrating the legacy framework layout.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.885Z"
fingerprint: 9d824279c17e964fbb529b56abe133ee75866b9c274a5a39b5d10da5c364bc76
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 3914
    end_line: 3960
  - path: "endfieldmodcontroller/launcher.py"
    line: 4227
    end_line: 4552
apis:
  - protocol: rpc
    path: "launcher.ensure_migoto_runtime"
    description:
      zh: >
          把 loader 运行时摆到游戏旁边；发现旧框架布局就顺手迁移。
          
      en: >
          Assemble the loader runtime beside the game, migrating the legacy framework layout if found.
          
  - protocol: rpc
    path: "launcher.launch_migoto_loader"
    description:
      zh: >
          拉起多开 loader exe。
          
      en: >
          Start the multi-loader exe.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.fs-util
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.detect
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.efmi-globals
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.data-root
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.guard
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.activation.stage
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.panel
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.logs
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.proc-monitor
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.safe-mode
    label: {zh: "调用其函数", en: "Calls its functions"}
---
