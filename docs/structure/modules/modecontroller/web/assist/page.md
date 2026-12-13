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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.023Z"
fingerprint: a27e2fa4607b113230a43aeac42d81fa064942a820ce47321e7da26f979f3d10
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
