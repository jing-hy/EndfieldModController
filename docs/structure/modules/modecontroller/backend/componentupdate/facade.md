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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.652Z"
fingerprint: 1b051d1fe2896adffe052972dce1efd2e9d34d6d50d85fd4a71cda808b7eae31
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
