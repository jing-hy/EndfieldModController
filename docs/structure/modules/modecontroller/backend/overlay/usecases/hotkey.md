---
uid: 56c4b131
id: modecontroller.backend.overlay.usecases.hotkey
parent: modecontroller.backend.overlay.usecases
tags: [overlay, hotkey]
name: {zh: "热键文本解析", en: "Hotkey Text Parsing"}
description:
  zh: >
      把 Ctrl+Alt+F9 解析成修饰键加虚拟键，也能还原成人读文本；解析不了返回 None，由调用方走备用组合而不静默。
      
  en: >
      把 Ctrl+Alt+F9 解析成修饰键加虚拟键，也能还原成人读文本；解析不了返回 None，由调用方走备用组合而不静默。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.373Z"
fingerprint: 052d9383120c96ae3ed38d6ad84cace680ec1b1023bcc4b790c6e927994dea90
source:
  - path: "endfieldmodcontroller/usecases/overlay/hotkey.py"
apis:
  - protocol: rpc
    path: "overlay.hotkey.parse_hotkey"
    description:
      zh: >
          文本 → 修饰键与虚拟键
          
      en: >
          Text to modifiers and virtual key
          
  - protocol: rpc
    path: "overlay.hotkey.format_hotkey"
    description:
      zh: >
          还原成人读文本
          
      en: >
          Format back to readable text
          
---
