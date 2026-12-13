---
uid: 66e62ab2
id: modecontroller.backend.launch.hot-reload
parent: modecontroller.backend.launch
name: {zh: "热重载（F10）", en: "Hot Reload (F10)"}
description:
  zh: >
      给正在运行的终末地发一次 F10（3DMigoto / EFMI 的 config_reload）：找游戏窗口、绕前台锁、SendInput，让改完的 ini 立刻生效。
      
  en: >
      Sends one F10 (3DMigoto/EFMI config_reload) to the running game: finds the window, bypasses the foreground lock, and injects the key so edited ini files take effect immediately.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T16:07:55.390Z"
fingerprint: 4512a61b8214558079d7cd2a031a92187542dfef3e2eae09a75010715e64a456
source:
  - path: "endfieldmodcontroller/hot_reload.py"
    line: 1
    end_line: 493
apis:
  - protocol: rpc
    path: "find_game_window"
    description:
      zh: >
          找到游戏窗口
          
      en: >
          Find the game window
          
  - protocol: rpc
    path: "pick_game_window"
    description:
      zh: >
          从候选窗口里挑最像游戏的
          
      en: >
          Pick the best game window candidate
          
  - protocol: rpc
    path: "list_game_windows"
    description:
      zh: >
          列出候选窗口
          
      en: >
          List candidate windows
          
  - protocol: rpc
    path: "window_keywords"
    description:
      zh: >
          识别游戏窗口的关键字
          
      en: >
          Keyword list for window detection
          
  - protocol: rpc
    path: "send_f10"
    description:
      zh: >
          发一次 F10 触发重载
          
      en: >
          Send F10 to trigger a reload
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
