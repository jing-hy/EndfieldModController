---
uid: b7c8d9e0
id: modecontroller.web.settings.sections.log
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "日志分区", en: "Log section"}
description:
  zh: >
      导出日志（诊断包）的大按钮；反馈问题时附上它。
      
  en: >
      One large button that exports the log bundle used for bug reports.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:16.754Z"
fingerprint: 0484fc33c5c783312f9595ec424a6a9acc4cb00493e8b722118df489baa9ee4e
source:
  - path: "frontend/src/components/settings/SettingsLogSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsLogSection.act"
    description:
      zh: >
          组件事件 act。
      en: >
          Component event act.
---
