---
uid: b2000009
id: modecontroller.web.viewmodels.use-theme
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "主题落到界面", en: "Theme Application"}
description:
  zh: >
      读本地存的偏好、写 data 属性与 localStorage。
      
  en: >
      Reads stored theme and applies it to the document.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:39.424Z"
fingerprint: 7eb16a9c650a2f0192241029ec437d3416b72282d2f4b040ab68e9e6f4821f6b
source:
  - path: "frontend/src/viewmodels/useTheme.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useTheme.readStoredTheme"
    description:
      zh: >
          readStoredTheme 的对外入口。
      en: >
          Public entry readStoredTheme of Theme Application.
  - protocol: rpc
    path: "viewmodels.useTheme.applyThemeToDocument"
    description:
      zh: >
          applyThemeToDocument 的对外入口。
      en: >
          Public entry applyThemeToDocument of Theme Application.
---
