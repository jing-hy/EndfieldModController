---
uid: b1d0d005
id: modecontroller.backend.launch.addons
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "add-on 开关与面板", en: "Add-on Switches & Panel"}
description:
  zh: >
      ReShade add-on 的停放/启用位置、统一面板与喂帧开关；面板热键解析。
      
  en: >
      Add-on parking/enabling, panel and feed switches, panel hotkey parsing.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.746Z"
fingerprint: ba98b11592c8f6f5ce2b9044579205f25b9a3338eb24a0f2bc9e8184fdbd3070
source:
  - path: "endfieldmodcontroller/launch/addons.py"
    line: 1
    end_line: 430
apis:
  - protocol: rpc
    path: "launch.addons.DLSS5_ADDON_GLOBS"
    description:
      zh: >
          DLSS5_ADDON_GLOBS
          
      en: >
          DLSS5_ADDON_GLOBS
          
deps:
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
