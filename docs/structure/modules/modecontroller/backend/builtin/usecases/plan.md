---
uid: cc09323c
id: modecontroller.backend.builtin.usecases.plan
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "选型与优先级", en: "Selection & Priority"}
description:
  zh: >
      离线优先还是上游优先、挑哪个资产、包里只要哪几个成员。
      
  en: >
      离线优先还是上游优先、挑哪个资产、包里只要哪几个成员。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f09ba056e1f6f9772387a22fa1c937d170a18a7ad734ed85f94e0c8d4df76839
source:
  - path: "endfieldmodcontroller/usecases/builtin/plan.py"
    line: 1
    end_line: 114
apis:
  - protocol: rpc
    path: "builtin.plan.resolve_asset"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
