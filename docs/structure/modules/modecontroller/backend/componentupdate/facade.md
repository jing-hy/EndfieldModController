---
uid: 463ff5af
id: modecontroller.backend.componentupdate.facade
parent: modecontroller.backend.componentupdate
tags: [refactor-v2]
name: {zh: "组件更新门面与组合根", en: "Component Update Facade"}
description:
  zh: >
      只做 re-export 与注入；32 个旧公开名逐项保持同一对象。
      
  en: >
      Re-exports and injection only; all 32 legacy public names stay the same objects.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.503Z"
fingerprint: 32687ec41361b0a8d9e59decc42173477aec7ed278099550b24da20fad4e7fff
source:
  - path: "endfieldmodcontroller/updates.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.facade.component_versions"
    description:
      zh: >
          各组件本机版本。
          
      en: >
          Local versions of every component.
          
  - protocol: rpc
    path: "componentupdate.facade.check_updates"
    description:
      zh: >
          检查更新。
          
      en: >
          Check for updates.
          
  - protocol: rpc
    path: "componentupdate.facade.run_component_updates"
    description:
      zh: >
          一键更新全部组件。
          
      en: >
          Update every component in one go.
          
---
