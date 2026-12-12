---
uid: 7c00e903
id: modecontroller.web.settings.dialog
parent: modecontroller.web.settings
tags: [frontend]
name: {zh: "设置浮窗外壳", en: "Settings dialog shell"}
description:
  zh: >
      遮罩 + 双栏 + 底栏；导航与关闭只在这里。
      
  en: >
      Overlay, columns, footer.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.011Z"
fingerprint: 68c0aba49c2ac0d82c0fdf95e4b376471aac8f441b40c41995639101c53d6466
source:
  - path: "frontend/src/components/SettingsDialog.vue"
apis:
  - protocol: file
    path: "SettingsDialog"
    description:
      zh: >
          纯数据/配置：设置浮窗外壳；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Settings dialog shell); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.settings.page
    label: {zh: "承载设置正文", en: "Hosts settings body"}
  - kind: call
    to: modecontroller.web.settings.about
    label: {zh: "切换说明", en: "Switches to about"}
  - kind: call
    to: modecontroller.web.viewmodels.use-settings-dialog
    label: {zh: "取得导航与滚动状态", en: "Gets navigation state"}
---
