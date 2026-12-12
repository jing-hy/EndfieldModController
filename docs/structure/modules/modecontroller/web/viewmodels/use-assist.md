---
uid: 08ad2902
id: modecontroller.web.viewmodels.use-assist
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "辅助页编排", en: "Assist flow"}
description:
  zh: >
      封面串行队列、就地菜单定位与动作、600ms 合并同步。
      
  en: >
      Cover queue, menu placement.
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.888Z"
fingerprint: ab67a0fbf86931df54045286359797d98ab8a047206dc8e1865ca96e13e38a77
source:
  - path: "frontend/src/viewmodels/useAssist.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.assist
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.domain.modlib
    label: {zh: "复用分组与互斥判断", en: "Reuses grouping rules"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
