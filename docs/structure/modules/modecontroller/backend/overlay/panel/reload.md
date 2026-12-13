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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.967Z"
fingerprint: 4a9520db4fb430bbe62c7f71761134c29d0959f1b166ff1e60f88c4afef43043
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
