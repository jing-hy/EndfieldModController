---
uid: cbd0e6d2
id: modecontroller.backend.reshade.usecases.ini-rules
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "INI 文本规则", en: "INI Text Rules"}
description:
  zh: >
      纯函数的 ini 规则：Apps= 行解析与写回、[STYLE] Font= 只在空值时改、第一人称开关、被停用文件名的还原。
      
  en: >
      Pure ini rules: parse and render Apps=, set [STYLE] Font= only when empty, read the first-person switch, restore disabled names.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.969Z"
fingerprint: 39188d3f906504a56bd0d16624ecbdeea7595a4da50769e55f87177dcb7f5e5e
source:
  - path: "endfieldmodcontroller/usecases/reshade/ini_rules.py"
    line: 1
    end_line: 110
apis:
  - protocol: rpc
    path: "reshade.ini_rules.parse_apps"
    description:
      zh: >
          把 `Apps=a;b,c` 解析成路径列表（逗号也当分隔符 —— 两种写法都出现过）。
          
      en: >
          Public entry parse_apps of INI Text Rules.
          
  - protocol: rpc
    path: "reshade.ini_rules.render_apps"
    description:
      zh: >
          把路径列表写回成一行 `Apps=...`（`\r\n` 结尾，与 ReShade 自己的写法一致）。
          
      en: >
          Public entry render_apps of INI Text Rules.
          
  - protocol: rpc
    path: "reshade.ini_rules.set_style_font"
    description:
      zh: >
          把 `[STYLE] Font=` 指向 `font`。
          
      en: >
          Public entry set_style_font of INI Text Rules.
          
  - protocol: rpc
    path: "reshade.ini_rules.camera_firstperson"
    description:
      zh: >
          `[endfield-enhancer] CameraFirstPerson=1` 吗（读不到/没这一项 = 不用第一人称）。
          
      en: >
          Public entry camera_firstperson of INI Text Rules.
          
  - protocol: rpc
    path: "reshade.ini_rules.strip_disable_suffix"
    description:
      zh: >
          从"被停用的文件名"里还原出原始文件名。
          
      en: >
          Public entry strip_disable_suffix of INI Text Rules.
          
---
