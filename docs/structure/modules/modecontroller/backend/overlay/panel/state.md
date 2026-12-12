---
uid: 5a0b1d28
id: modecontroller.backend.overlay.panel.state
parent: modecontroller.backend.overlay.panel
tags: [panel, state]
name: {zh: "档位状态", en: "Option State"}
description:
  zh: >
      读当前档位（读不到或值不在候选里就给 -1，下次点击落到第一档），并把还没记录过的档位补写进 ini。
      
  en: >
      读当前档位（读不到或值不在候选里就给 -1，下次点击落到第一档），并把还没记录过的档位补写进 ini。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.806Z"
fingerprint: c94c64925537362b4646cb3fc1165963f22424c0af8df5a50f62d1ecb90ee748
source:
  - path: "endfieldmodcontroller/usecases/panel/state.py"
apis:
  - protocol: rpc
    path: "panel.state.current_index"
    description:
      zh: >
          当前档位
          
      en: >
          Current option index
          
  - protocol: rpc
    path: "panel.state.record_missing"
    description:
      zh: >
          补记没落盘的档位
          
      en: >
          Backfill unrecorded options
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.panel.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.overlay.panel.views
    label: {zh: "调用", en: "Calls"}
---
