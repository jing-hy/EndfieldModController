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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.441Z"
fingerprint: e6ca088ece61f97c7dce6fd06eb5f6e8af84b3046e948b60fe9e32482e569aab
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
