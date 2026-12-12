---
uid: c7a1d002
id: modecontroller.backend.game.clean.adapter
parent: modecontroller.backend.game.clean
tags: [clean]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把用例层声明的五个端口逐个薄转发：文件与清单、游戏目录与注入判定（ReShade 卡）、原版基线（game_original）、进程、版本形态。零判断，参数与异常与拆包前一一对应。
      
  en: >
      Thinly forwards the five ports declared by the use-case layer: files and manifests, game folder and injection judgement (ReShade card), original baseline (game_original), processes, edition. No decisions; parameters and exceptions match the pre-split code.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.510Z"
fingerprint: ebd49595882d8ec6cbc53eca2be3564f17f15c660b521606a5f4e35004a3dce6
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
    to: modecontroller.backend.game.clean.interface.files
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
