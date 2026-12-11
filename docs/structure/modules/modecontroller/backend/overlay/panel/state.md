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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.372Z"
fingerprint: 2f58ec9984ab284f6afbb9d2644961442f3b61f3de137b823e60b16ad2831a46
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
