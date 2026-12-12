---
uid: 16071cb8
id: modecontroller.backend.appupdate.facade
parent: modecontroller.backend.appupdate
tags: [refactor-v2]
name: {zh: "自更新门面与组合根", en: "Self Update Facade"}
description:
  zh: >
      只做 re-export 与注入；旧公开名与打桩点全部保留。
      
  en: >
      Re-exports and injection only; every legacy public name and stub point is kept.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.487Z"
fingerprint: 7074cafa8683c54ea49cfb534d2657ac20048cc51019aa774fdd41f62cb86a25
source:
  - path: "endfieldmodcontroller/selfupdate.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.facade.check_update"
    description:
      zh: >
          查最新版（按通道 + 缓存）。
          
      en: >
          Check the latest release by channel with caching.
          
  - protocol: rpc
    path: "appupdate.facade.apply_update"
    description:
      zh: >
          退出后替换自己。
          
      en: >
          Swap in the new build after exit.
          
---
