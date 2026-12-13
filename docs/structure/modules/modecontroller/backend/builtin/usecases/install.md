---
uid: 12efcdee
id: modecontroller.backend.builtin.usecases.install
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "安装器", en: "Installers"}
description:
  zh: >
      XXMI / XXMI-Libs / EFMI / Poser 四个安装器各自的「查 → 下 → 解 → 落 → 记 marker」。
      
  en: >
      XXMI / XXMI-Libs / EFMI / Poser 四个安装器各自的「查 → 下 → 解 → 落 → 记 marker」。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.917Z"
fingerprint: 1c276f968c6bd74865672de89b26f3468a339ef5631435bca64eda6b71211823
source:
  - path: "endfieldmodcontroller/usecases/builtin/install.py"
    line: 1
    end_line: 280
apis:
  - protocol: rpc
    path: "builtin.install.ensure_xxmi"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.install.ensure_poser"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases.staging
    label: {zh: "装完按生效 EFMI 对齐", en: "Aligns staging after install"}
---
