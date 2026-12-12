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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.545Z"
fingerprint: a6e7bca393d5c623ca17073d72196462f55de992606d60b7edadc10cef990ce8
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
