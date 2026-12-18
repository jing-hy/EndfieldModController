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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:42:32.038Z"
fingerprint: ba591ee455700cf9f7384eb4d327a36dd20dd479100f473c146ed39268de5421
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
