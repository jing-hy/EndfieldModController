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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.750Z"
fingerprint: ffaea80b74eeb010492971af8690ca0dd70ee9cea324dd5c894eb3c37db4f341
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
