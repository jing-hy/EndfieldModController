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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.029Z"
fingerprint: 8f57fb1172ae11f3fb3dd3decdcdedb74d32d7053ae61155cef9f2158e21b775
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
