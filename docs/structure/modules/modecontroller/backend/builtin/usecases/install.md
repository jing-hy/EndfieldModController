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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 931e53d2449b0f13185e44f15e3eb2aeccceb0d1b9308d0c34aab81c0e667dbe
source:
  - path: "endfieldmodcontroller/usecases/builtin/install.py"
    line: 1
    end_line: 376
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
