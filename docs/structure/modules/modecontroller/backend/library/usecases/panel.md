---
uid: 2ef4c79e
id: modecontroller.backend.library.usecases.panel
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "面板遥控", en: "Panel Remote Control"}
description:
  zh: >
      MC_Panel 段落注入、条件→开关映射、面板列表写入。
      
  en: >
      MC_Panel 段落注入、条件→开关映射、面板列表写入。
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.340Z"
fingerprint: c01a8bcac299c27cf7f8f2e1b3fff7f5346c65e24432751dd6971f90d8ac42ec
source:
  - path: "endfieldmodcontroller/usecases/library/panel.py"
    line: 1
    end_line: 203
apis:
  - protocol: rpc
    path: "panel_list_section"
    description:
      zh: >
          对外接口 panel_list_section
          
      en: >
          Public entry panel_list_section
          
  - protocol: rpc
    path: "condition_switches"
    description:
      zh: >
          对外接口 condition_switches
          
      en: >
          Public entry condition_switches
          
  - protocol: rpc
    path: "next_step_lines"
    description:
      zh: >
          对外接口 next_step_lines
          
      en: >
          Public entry next_step_lines
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
---
