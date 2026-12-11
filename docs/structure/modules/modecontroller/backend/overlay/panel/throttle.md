---
uid: e8fd79cd
id: modecontroller.backend.overlay.panel.throttle
parent: modecontroller.backend.overlay.panel
tags: [panel, throttle]
name: {zh: "点击节流", en: "Tap Throttle"}
description:
  zh: >
      同一个动作的最小点击间隔，防止连点把档位推过头。
      
  en: >
      同一个动作的最小点击间隔，防止连点把档位推过头。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.372Z"
fingerprint: 72e52cfe9e16b8d62dbe785e51b67f50ca81be2d8bd9078a8c1b9f3ae2acd285
source:
  - path: "endfieldmodcontroller/usecases/panel/throttle.py"
apis:
  - protocol: rpc
    path: "panel.throttle.allow"
    description:
      zh: >
          同一动作的最小点击间隔
          
      en: >
          Minimum interval between taps
          
---
