---
uid: 1742146a
id: modecontroller.web.assist.page
parent: modecontroller.web.assist
tags: [frontend]
name: {zh: "辅助页装配", en: "Assist page assembly"}
description:
  zh: >
      只装配操作条 / 唯一卡（加载-空-分组）/ ⋯ 菜单浮层。
      
  en: >
      Assembles toolbar, card, menu.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:26.078Z"
fingerprint: b5c298d829be495376a2b8011758da0b65dc1007e77222747d41fbac071c480a
source:
  - path: "frontend/src/pages/AssistPage.vue"
apis:
  - protocol: file
    path: "AssistPage"
    description:
      zh: >
          纯数据/配置：辅助页装配；没有可调用入口，值直接从这里取。
      en: >
          Pure data or configuration (Assist page assembly); nothing callable, values are read directly.
deps:
  - kind: call
    to: modecontroller.web.assist.cards
    label: {zh: "装配三块组件", en: "Assembles three components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-assist
    label: {zh: "取得状态与动作", en: "Gets state and actions"}
---
