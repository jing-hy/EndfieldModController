---
uid: bf785c8c
id: modecontroller.backend.shell.interface.webview
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "窗口与 GUI 循环", en: "Window & GUI Loop"}
description:
  zh: >
      建主窗与面板窗、初始底色、允许选中文字、挂关窗回调、启动 GUI 循环。
      
  en: >
      建主窗与面板窗、初始底色、允许选中文字、挂关窗回调、启动 GUI 循环。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.695Z"
fingerprint: 1ef4638f6215dac34c9fb61b8ce4bff087f67ce34ad3fcbaf014bd82c1b25dd5
source:
  - path: "endfieldmodcontroller/shell/webview.py"
apis:
  - protocol: rpc
    path: "shell.webview.create_main_window"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "shell.webview.start"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
