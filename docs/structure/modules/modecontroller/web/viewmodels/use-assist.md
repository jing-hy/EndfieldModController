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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.029Z"
fingerprint: d87c617726a620f06518ede8596313ce3cbb46f5ecd7750551fe582afe3a5a1f
source:
  - path: "frontend/src/viewmodels/useAssist.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useAssist.useAssist"
    description:
      zh: >
          useAssist 的对外入口。
          
      en: >
          Public entry useAssist of Assist flow.
          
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
