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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.991Z"
fingerprint: e04401380abc35fd915aeed641a19d4b69d00d2eb6df371c9546ee9928d56b89
source:
  - path: "endfieldmodcontroller/usecases/config/validate.py"
    line: 1
    end_line: 55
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
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "查磁盘与库重叠", en: "Checks disk and overlap"}
---
