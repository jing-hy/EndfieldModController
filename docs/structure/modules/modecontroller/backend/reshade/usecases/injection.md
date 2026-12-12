---
uid: 5528c212
id: modecontroller.backend.reshade.usecases.injection
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "游戏注入审计与还原", en: "Game Injection Audit"}
description:
  zh: >
      看清游戏目录里被注入了什么并分类（我们的 loader / OptiScaler / 游戏自带 DLSS / 被替换的系统模块），按类停用与还原，一律改名不删。
      
  en: >
      Classifies what is injected into the game folder (our loader, OptiScaler, the game's own DLSS, a replaced system module) and disables/restores by class, renaming rather than deleting.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.682Z"
fingerprint: c49d2a8055e2b4d2e8782bf18c36f819fc1da5a0819570356d40b3d54d62caa4
source:
  - path: "endfieldmodcontroller/usecases/reshade/injection.py"
    line: 1
    end_line: 464
apis:
  - protocol: rpc
    path: "reshade_integration.audit_game_dir_injections"
    description:
      zh: >
          列清游戏目录里被注入了什么并分类。
          
      en: >
          List what is injected into the game folder, classified.
          
  - protocol: rpc
    path: "reshade_integration.disable_game_dir_injections"
    description:
      zh: >
          按类选择性停用，而不是一删了之。
          
      en: >
          Disable one injection class selectively rather than nuking everything.
          
  - protocol: rpc
    path: "reshade_integration.optiscaler_present"
    description:
      zh: >
          装了 OptiScaler 吗（它会截获所有 NGX 调用）。
          
      en: >
          Is OptiScaler present (it intercepts every NGX call).
          
  - protocol: rpc
    path: "reshade_integration.native_dlss_present"
    description:
      zh: >
          游戏自带原生 DLSS 吗（是的话喂帧组件该退位）。
          
      en: >
          Does the game ship its own native DLSS (then our feed add-on should stand down).
          
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.detect
    label: {zh: "先探测", en: "Detects first"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.ini-rules
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.reshade.usecases.paths
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
