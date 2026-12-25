---
uid: 7b4e2f91
id: modecontroller.backend.eff.usecases.hotkey
parent: modecontroller.backend.eff.usecases
tags: [eff-integration]
name: {zh: "EFF 唤起快捷键读写", en: "EFF GUI Hotkey Ini Codec"}
description:
  zh: >
      纯文本读取与原地更新游戏目录 plugin/eff.ini 中 [Hotkeys] gui= 配置，完整保留注释与其它项。

  en: >
      Pure text reader and in-place updater for [Hotkeys] gui= in plugin/eff.ini while preserving comments and other keys.

source:
  - path: "endfieldmodcontroller/usecases/eff/hotkey.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.hotkey.read_gui_hotkey"
    description:
      zh: >
          读取 eff.ini 中 [Hotkeys] gui= 的值
      en: >
          Read [Hotkeys] gui= value from eff.ini
  - protocol: rpc
    path: "eff.hotkey.apply_gui_hotkey"
    description:
      zh: >
          原地更新 eff.ini 中 [Hotkeys] gui= 的值
      en: >
          Update [Hotkeys] gui= in eff.ini in place
---
