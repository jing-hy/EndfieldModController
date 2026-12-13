---
uid: b2c3d4e5
id: modecontroller.backend.messages.ui
parent: modecontroller.backend.messages
tags: [backend, copy]
name: {zh: "界面与会话文案", en: "UI and session copy"}
description:
  zh: >
      接口层与界面会话返回的提示文案（单键登记，改文案只改这里）。
      
  en: >
      Prompt copy returned by the interface layer and session use cases.
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.398Z"
fingerprint: 73cd1efce15ec505c345dc82ea83a28fdd264be7da26a8cd3c7f8606c3ef12b9
source:
  - path: "endfieldmodcontroller/messages/ui.py"
apis:
  - protocol: file
    path: "ui"
    description:
      zh: >
          纯数据/配置：界面与会话文案；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (UI and session copy); nothing callable, values are read directly.
          
---
