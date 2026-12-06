---
uid: 2ae97c2c
id: modecontroller.backend.launch.nr-autostart
parent: modecontroller.backend.launch
name: {zh: "NR 自动开关", en: "NR Auto Toggle"}
description:
  zh: >
      等第一人称插件的相机 hook 装好后替用户在游戏里按一次 NR 开关，避免 NR 抢先占 trampoline 让相机 hook 报 error 8。
      
  en: >
      Presses the NR toggle once the first-person camera hook is installed, so NR never grabs the trampoline first and breaks the hook with error 8.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.236Z"
fingerprint: 899cce8b28b3c19abeb804cc90e5765a11378362f7e2d0548bf3b016f78a91a8
source:
  - path: "endfieldmodcontroller/nr_autostart.py"
    line: 1
    end_line: 266
apis:
  - protocol: rpc
    path: "arm"
    description:
      zh: >
          进入等待 hook 就绪的状态
          
      en: >
          Arm until the hook is ready
          
  - protocol: rpc
    path: "poll"
    description:
      zh: >
          轮询日志决定何时按键
          
      en: >
          Poll the log to decide when to press
          
  - protocol: rpc
    path: "state"
    description:
      zh: >
          当前自动开关状态
          
      en: >
          Current auto-toggle state
          
  - protocol: rpc
    path: "reset"
    description:
      zh: >
          重置内部状态
          
      en: >
          Reset internal state
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.hot-reload
    label: {zh: "调用其函数", en: "Calls its functions"}
---
