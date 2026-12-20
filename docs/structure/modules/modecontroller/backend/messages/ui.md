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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 4d72514604f649dc8dd752d745cc99f0dccccdfdbc78b231ad80bc6efe284706
source:
  - path: "endfieldmodcontroller/messages/ui.py"
    line: 1
    end_line: 284
apis:
  - protocol: file
    path: "ui"
    description:
      zh: >
          纯数据/配置：界面与会话文案；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (UI and session copy); nothing callable, values are read directly.
          
---
