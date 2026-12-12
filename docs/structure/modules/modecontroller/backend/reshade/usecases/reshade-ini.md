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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.816Z"
fingerprint: f2f139370bd85286bec8353de9a3937df79b4f5ddc10e9063324a186b2e3ff9f
source:
  - path: "endfieldmodcontroller/usecases/reshade/reshade_ini.py"
    line: 1
    end_line: 86
apis:
  - protocol: rpc
    path: "reshade.reshade_ini.firstperson_camera_wanted"
    description:
      zh: >
          用户**要不要用第一人称**（`[endfield-enhancer] CameraFirstPerson=1`）。
          
      en: >
          Public entry firstperson_camera_wanted of ReShade Effective INI.
          
  - protocol: rpc
    path: "reshade.reshade_ini.ensure_panel_font"
    description:
      zh: >
          让 ReShade 用一个**带中文字形**的字体，否则面板里的中文全是方块。
          
      en: >
          Public entry ensure_panel_font of ReShade Effective INI.
          
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.ini-rules
    label: {zh: "调用其函数", en: "Calls its functions"}
---
