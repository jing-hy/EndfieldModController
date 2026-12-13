---
uid: 60b90ab1
id: modecontroller.backend.overlay.interface.win32
parent: modecontroller.backend.overlay.interface
tags: [overlay, win32]
name: {zh: "Win32 句柄与签名", en: "Win32 Handles & Signatures"}
description:
  zh: >
      user32 / gdi32 的函数签名与句柄只建一次、全模块复用；集中声明本域用到的常量与结构体。
      
  en: >
      user32 / gdi32 的函数签名与句柄只建一次、全模块复用；集中声明本域用到的常量与结构体。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.966Z"
fingerprint: c499b8da782d98255e58a1b6c7847025286879ec9006d866c2ffc9433612580c
source:
  - path: "endfieldmodcontroller/overlay/win32.py"
apis:
  - protocol: rpc
    path: "overlay.win32.user32"
    description:
      zh: >
          user32 函数表（一次建好）
          
      en: >
          user32 function table, built once
          
---
