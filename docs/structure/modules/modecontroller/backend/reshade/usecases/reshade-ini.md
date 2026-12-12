---
uid: 2666dcef
id: modecontroller.backend.reshade.usecases.reshade-ini
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "ReShade 生效 ini", en: "ReShade Effective INI"}
description:
  zh: >
      读游戏真正加载的那份 ReShade.ini：面板中文字体（写前备份、不覆盖用户已设）与第一人称开关。
      
  en: >
      Reads the ReShade.ini the game actually loads: the panel CJK font (backup first, never overwrite a user choice) and the first-person switch.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.553Z"
fingerprint: f2f139370bd85286bec8353de9a3937df79b4f5ddc10e9063324a186b2e3ff9f
source:
  - path: "endfieldmodcontroller/usecases/reshade/reshade_ini.py"
    line: 1
    end_line: 86
apis: []
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.ini-rules
    label: {zh: "调用其函数", en: "Calls its functions"}
---
