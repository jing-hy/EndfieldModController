---
uid: "84929294"
id: modecontroller.backend.appupdate.usecases.cleanup
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "启动清理", en: "Startup Cleanup"}
description:
  zh: >
      上次留下的 .old/.new/.vbs 与过期包。
      
  en: >
      Leftover .old/.new/.vbs files and stale payloads.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.489Z"
fingerprint: 4d00e95555b42ed10d725eebb89ba203ca89bc07cf16a7d1a0c7d095356fb9e1
source:
  - path: "endfieldmodcontroller/usecases/appupdate/cleanup.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.cleanup.cleanup_stale"
    description:
      zh: >
          清掉过期残留。
          
      en: >
          Remove stale leftovers.
          
---
