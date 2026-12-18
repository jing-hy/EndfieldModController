---
uid: a7b8c9d0
id: modecontroller.backend.messages.domains
parent: modecontroller.backend.messages
tags: [backend, copy]
name: {zh: "跨域公共文案", en: "Cross-domain copy"}
description:
  zh: >
      多个域共用的提示文案（例如「未定位到游戏目录」），避免各写一份。
      
  en: >
      Copy shared by several domains, so the same sentence is not written twice.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.764Z"
fingerprint: e3e030300a67a0b9fea276c80d46c8cf848bff561be16b0dda5008937da4cd05
source:
  - path: "endfieldmodcontroller/messages/domains.py"
apis:
  - protocol: file
    path: "domains"
    description:
      zh: >
          纯数据/配置：跨域公共文案；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Cross-domain copy); nothing callable, values are read directly.
          
---
