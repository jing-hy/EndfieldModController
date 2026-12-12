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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.625Z"
fingerprint: 5ab9d615957a9a087398f5df76fa9a928e8f1e77d074bd195f23117255a04b90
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
