---
uid: c7a1d002
id: modecontroller.backend.gameclean.adapter
parent: modecontroller.backend.gameclean
tags: [clean]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把用例层声明的五个端口逐个薄转发：文件与清单、游戏目录与注入判定（ReShade 卡）、原版基线（game_original）、进程、版本形态。零判断，参数与异常与拆包前一一对应。
      
  en: >
      Thinly forwards the five ports declared by the use-case layer: files and manifests, game folder and injection judgement (ReShade card), original baseline (game_original), processes, edition. No decisions; parameters and exceptions match the pre-split code.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.731Z"
fingerprint: fac1b3764fab2a102e398b7e05dbd3559b9dcc6297350805f899e01063cfb2dc
source:
  - path: "endfieldmodcontroller/adapters/gameclean_ports.py"
    line: 1
    end_line: 185
apis:
  - protocol: rpc
    path: "game.adapter.GameCleanPorts"
    description:
      zh: >
          GameCleanPorts
          
      en: >
          GameCleanPorts
          
deps:
  - kind: reference
    to: modecontroller.backend.gameclean.interface.files
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "游戏目录与注入判定", en: "Game dir & injections"}
  - kind: call
    to: modecontroller.backend.baseline.facade
    label: {zh: "原版基线", en: "Original baseline"}
  - kind: call
    to: modecontroller.backend.config.edition
    label: {zh: "版本形态", en: "Edition form"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "进程探测", en: "Process probing"}
---
