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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.727Z"
fingerprint: a1a21161bf489cd61677767bddc33063fc1e927efacc071799f7e1401cd8ef28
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
