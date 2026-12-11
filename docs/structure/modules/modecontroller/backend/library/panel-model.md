---
uid: 7c41e0a2
id: modecontroller.backend.library.panel-model
parent: modecontroller.backend.library
tags: [panel, overlay, actions]
name: {zh: "面板动作模型", en: "Panel Action Model"}
description:
  zh: >
      把 actions.json 的每个动作变成「可点的一颗按钮」并算下一档：cycle 取下一个候选值、toggle 取反，写进 d3dx_user.ini 后由调用方触发 F10 重载。这是外部面板为什么能改档位的全部依据——合成按键在终末地被吞（见 addon.vkey-inject），持久变量 + 重载是唯一官方入口。
      
  en: >
      Turns each actions.json entry into one clickable item and computes its next option: cycle advances to the next candidate value, toggle flips it, writing into d3dx_user.ini while the caller triggers an F10 reload. This is the whole basis for an external panel being able to change options — synthetic input is swallowed in Endfield (see addon.vkey-inject), so persisted variables plus reload are the only official path.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.015Z"
fingerprint: a4d0fd8b6aa9966e6e1ea8255b7f544bd0cab6eeab79d71705448e676dd14c6f
source:
  - path: "endfieldmodcontroller/panel_model.py"
    line: 152
    end_line: 165
  - path: "endfieldmodcontroller/panel_model.py"
    line: 211
    end_line: 259
  - path: "endfieldmodcontroller/panel_model.py"
    line: 287
    end_line: 314
apis:
  - protocol: rpc
    path: "load_views"
    description:
      zh: >
          读 actions.json 并给出可切换判定（不能切换的带人话原因）。
          
      en: >
          Read actions.json and classify switchable vs unsupported with a human reason.
          
  - protocol: rpc
    path: "apply_action"
    description:
      zh: >
          把动作切到下一档：只改目标行，返回从什么到什么、是否需要重载。
          
      en: >
          Advance one action: touch only the target lines, report from/to and whether a reload is needed.
          
  - protocol: rpc
    path: "group_views"
    description:
      zh: >
          按角色到 Mod 分组，给面板两栏渲染。
          
      en: >
          Group by character then mod for the two-pane overlay.
          
deps:
  - kind: call
    to: modecontroller.backend.library.usecases.uservars
    label: {zh: "写 d3dx_user.ini 的持久变量", en: "Writes d3dx_user.ini values"}
---
