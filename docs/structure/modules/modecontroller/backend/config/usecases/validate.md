---
uid: 10bb4d17
id: modecontroller.backend.config.usecases.validate
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "配置校验", en: "Config Validation"}
description:
  zh: >
      启动前最后一道：四条路径填了却找不到就拦住；staging 与 Mod 库重叠必须拦住（清理 staging 是无条件 rmtree，重叠就是把用户的库删了）。Lite 版跳过 ReShade 底座那条 —— 那一版根本不含它。
      
  en: >
      The last gate before launch: a configured path that is missing blocks, and staging overlapping the Mod library must block (staging cleanup is an unconditional rmtree, so overlap deletes the user's library). Lite skips the ReShade base check because it ships without one.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.669Z"
fingerprint: c61f09c4484124fa78d291388dff5c8ee08687bfb23231af60018de5671b389e
source:
  - path: "endfieldmodcontroller/usecases/config/validate.py"
    line: 1
    end_line: 65
apis:
  - protocol: rpc
    path: "config.usecases.validate:validate"
    description:
      zh: >
          返回拦住启动的问题清单
          
      en: >
          Returns problems blocking startup
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases.paths
    label: {zh: "用路径规则判存在", en: "Uses path rules"}
  - kind: call
    to: modecontroller.backend.config.usecases.staging
    label: {zh: "拦内外混用", en: "Blocks mixed built-in/external"}
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "查磁盘与库重叠", en: "Checks disk and overlap"}
---
