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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.009Z"
fingerprint: d7bf00ef4ab9defd128da829eaf7744a3fb9ce54d648535385b56380f6f8bda7
source:
  - path: "endfieldmodcontroller/launch/addons.py"
    line: 1
    end_line: 430
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
