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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.372Z"
fingerprint: 2cf0622577d87940fe3c4f89a9ec311da8151bae8adfbd4151569285c4dee1ab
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
