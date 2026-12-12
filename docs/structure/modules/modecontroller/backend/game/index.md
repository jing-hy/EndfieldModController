---
uid: b1c0b009
id: modecontroller.backend.game
parent: modecontroller.backend
tags: [game, inject]
name: {zh: "游戏目录侧集成", en: "Game-Side Integrations"}
description:
  zh: >
      游戏目录侧的集成：注入器、文件锁持有者查询、摆姿插件、着色器缓存清理。游戏目录的审计/净化/还原自成「游戏目录审计与还原」域。
      
  en: >
      Game-folder side integrations: the DLL injector, file-lock holder query, the Poser plugin and shader-cache cleanup. Audit/clean/restore has its own domain.
      
revision: a178087f16b0edec86a84ef8add302c342594708
updated_at: "2026-12-12T07:39:11.163Z"
fingerprint: d50801de8b884072957b71f678cd8859241f5dffd8c564f3f39f39056f225270
source:
  - path: "endfieldmodcontroller/poser.py"
    line: 1
    end_line: 694
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.builtin.facade
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.poser
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.edition
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.gameclean.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.deps.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
---
