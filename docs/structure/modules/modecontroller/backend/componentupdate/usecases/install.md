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
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.862Z"
fingerprint: 39c90c6973e3900c3a9ea4941988b44892f6049201e14ac2aa15a8aca0fd3d15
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
