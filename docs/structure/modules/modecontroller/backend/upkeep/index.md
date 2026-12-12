---
uid: b1c0b00b
id: modecontroller.backend.upkeep
parent: modecontroller.backend
tags: [maintenance, update]
name: {zh: "修复备份与更新", en: "Repair, Backup & Updates"}
description:
  zh: >
      长期维护：把用户移出的 Mod 放回回收区、把库镜像到备份仓、检查并执行程序自更新，以及拉取可阻断启动的远端公告与异常预警。
      
  en: >
      Keeping things healthy over time: trashing user-removed mods, mirroring the library, checking and applying program self-updates, and fetching remote announcements that can gate a launch.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.705Z"
fingerprint: c95909c7503190456bece7053d1d7fc166b5ac4556ba11cfd1f52c9f1b7532aa
source:
  - path: "endfieldmodcontroller/modlib.py"
    line: 1
    end_line: 57
  - path: "endfieldmodcontroller/modbackup.py"
    line: 1
    end_line: 366
  - path: "endfieldmodcontroller/updates.py"
    line: 1
    end_line: 771
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.version
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.builtin.facade
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.rabbitfx
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.jiggle-efmi
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.upkeep.modbackup
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.github
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.download
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.poser
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.componentupdate.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
---
