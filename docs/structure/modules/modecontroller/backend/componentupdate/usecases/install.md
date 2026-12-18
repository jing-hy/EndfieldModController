---
uid: bb5bfae6
id: modecontroller.backend.componentupdate.usecases.install
parent: modecontroller.backend.componentupdate.usecases
tags: [refactor-v2]
name: {zh: "执行更新", en: "Update Execution"}
description:
  zh: >
      ReShade 底座替换、乳摇工具包替换、Poser 安装包 + 它自己的安装向导。
      
  en: >
      ReShade base replacement, SBM tool-pack replacement, and the Poser pack plus its own installer wizard.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.658Z"
fingerprint: 6324c905f41e6115ccd09e911fa33effd377de979c66517a6767908fb088d42e
source:
  - path: "endfieldmodcontroller/usecases/componentupdate/install.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.install.install"
    description:
      zh: >
          执行一个组件的更新。
          
      en: >
          Update one component.
          
---
