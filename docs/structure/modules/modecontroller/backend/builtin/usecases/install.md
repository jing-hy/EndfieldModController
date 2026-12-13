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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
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
