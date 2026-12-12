---
uid: b2000006
id: modecontroller.web.domain.theme
parent: modecontroller.web.domain
tags: [frontend, domain]
name: {zh: "主题白名单", en: "Theme Whitelist"}
description:
  zh: >
      底色与强调色白名单 + 旧值迁移 + 非法值回落。
      
  en: >
      Theme whitelists and normalisation.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:48.132Z"
fingerprint: d82028254e15b3ff4555c02486872a11e6109189b28cd102ffcb9914a521d52c
source:
  - path: "frontend/src/domain/theme.ts"
apis:
  - protocol: rpc
    path: "domain.theme.THEME_BASES"
    description:
      zh: >
          THEME_BASES 的对外入口。
      en: >
          Public entry THEME_BASES of Theme Whitelist.
  - protocol: rpc
    path: "domain.theme.THEME_ACCENTS"
    description:
      zh: >
          THEME_ACCENTS 的对外入口。
      en: >
          Public entry THEME_ACCENTS of Theme Whitelist.
  - protocol: rpc
    path: "domain.theme.normalizeTheme"
    description:
      zh: >
          normalizeTheme 的对外入口。
      en: >
          Public entry normalizeTheme of Theme Whitelist.
---
