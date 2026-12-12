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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.505Z"
fingerprint: b3f774a01fd3c4731333503101fdd41b9b52bc19d372c5529cbd814eef77d83f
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
