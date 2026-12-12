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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.517Z"
fingerprint: e44bbd9ecc19098a558e06cb3638e0386bfcac7459a004295f3195a9447af068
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
