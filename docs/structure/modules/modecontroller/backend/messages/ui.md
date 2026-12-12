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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:08.800Z"
fingerprint: 66572e5121eeb2e3a91c2865d93a0b2b30406dbefa49c00b09419a3e889b8493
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
