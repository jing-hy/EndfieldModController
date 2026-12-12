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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.474Z"
fingerprint: 4bf69cba8eca125394a114230643ef27e1a5768dd81d6889b09bf940f7aaa3f8
source:
  - path: "endfieldmodcontroller/usecases/builtin/plan.py"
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
