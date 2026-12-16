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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:04:47.945Z"
fingerprint: 0f6cfc2550cb72b229c263e5e503a659689e36c8cc98b68e93a235dd0f2c421c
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
