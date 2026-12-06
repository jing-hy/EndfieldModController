---
uid: b1d0e002
id: modecontroller.backend.selfcheck.dlss5
parent: modecontroller.backend.selfcheck
tags: [dlss5]
name: {zh: "DLSS5 检查", en: "DLSS5 Checks"}
description:
  zh: >
      DLSS5 出帧前要验的全部：dlss5 目录、shader 套装、preset（且不能砸掉 ReShade 自己写的激活状态）、显卡代次支持、NGX 是否被第三方截获、上次 NR 到底绑上没有、喂帧是否冗余，以及 NRStyle 只报不改的规矩。
      
  en: >
      Everything DLSS5 needs verified before it can show a frame: the dlss5 folder, the shader set, the preset (and not nuking ReShade's own activation flags), GPU generation support, third-party NGX interception, whether the NR path bound last run, feeder redundancy, and the NRStyle report-only rule.
      
revision: 5ab3199b627be2911ff87c6a821aa7fe5c883fd6
updated_at: "2026-12-06T02:38:45.852Z"
fingerprint: 10665847b512d52c7b205c27f1d1fe0754abfe9f816ea6b1c395a2b4ff065a88
source:
  - path: "endfieldmodcontroller/initialize.py"
    line: 886
    end_line: 3271
apis:
  - protocol: rpc
    path: "dlss5_dir"
    description:
      zh: >
          自检项 key：dlss5 目录与其中的组件是否就位。
          
      en: >
          Self-check key: the dlss5 folder and its payload are present.
          
  - protocol: rpc
    path: "dlss5_shaders"
    description:
      zh: >
          自检项 key：shader 套装（标准头 + DLSS5_Feed.fx + iMMERSE）是否齐。
          
      en: >
          Self-check key: the shader set (standard headers + DLSS5_Feed.fx + iMMERSE) is complete.
          
  - protocol: rpc
    path: "dlss5_preset"
    description:
      zh: >
          自检项 key：preset 是否两项都启用且顺序正确 —— 修它时**不能砸掉 ReShade 自己写的激活状态**。
          
      en: >
          Self-check key: the preset enables both techniques in the right order — and repairing it must not clobber ReShade's own flags.
          
  - protocol: rpc
    path: "dlss5_gpu_support"
    description:
      zh: >
          自检项 key：这一代显卡到底能不能跑 DLSS5（**永远 ok** —— 硬件支持范围不是用户的故障）。
          
      en: >
          Self-check key: this GPU generation can run DLSS5 at all (always ok — a hardware limit is not a user's fault).
          
deps:
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "用设备事实", en: "Uses device facts"}
  - kind: call
    to: modecontroller.backend.game.poser
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.detect
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.jiggle
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.util
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.panel
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.shell.overlay-host
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-baseline
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.jiggle-efmi
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.activation.stage
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.ini-sanitize
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.fs-util
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.conflict-state
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.game-original
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.classify
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.detect
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.memory
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.upkeep.component-updates
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.selfcheck.mods
    label: {zh: "导入并使用", en: "Imports and uses"}
---
