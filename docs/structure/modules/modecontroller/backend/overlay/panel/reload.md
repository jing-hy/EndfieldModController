---
uid: a8da5ecd
id: modecontroller.backend.overlay.panel.reload
parent: modecontroller.backend.overlay.panel
tags: [panel, reload]
name: {zh: "重载合并", en: "Reload Coalescing"}
description:
  zh: >
      把短时间内的多次 F10 合并成一次，并把结果留在状态里给面板读；切档与手动重载共用它。
      
  en: >
      把短时间内的多次 F10 合并成一次，并把结果留在状态里给面板读；切档与手动重载共用它。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.548Z"
fingerprint: 19800e3b4301b9e066a8120f1c9240cbfb024bf8916ea4a2a7f33b9670746392
source:
  - path: "endfieldmodcontroller/usecases/panel/reload.py"
apis:
  - protocol: rpc
    path: "panel.reload.schedule"
    description:
      zh: >
          把多次 F10 合并成一次
          
      en: >
          Coalesce repeated F10s
          
---
