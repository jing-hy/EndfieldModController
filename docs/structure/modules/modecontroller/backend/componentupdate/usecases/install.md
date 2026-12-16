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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:04:47.945Z"
fingerprint: 263c0c17df1825588947c68507804d99a26461077f78abf899f0f7406d0d0966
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
