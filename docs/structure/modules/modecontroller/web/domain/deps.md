---
uid: "89019429"
id: modecontroller.web.domain.deps
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "依赖判断", en: "Dependency judgement"}
description:
  zh: >
      组件清单整形、就位/缺失计数、徽章语气、进度口径（纯函数）。
      
  en: >
      Component shaping, counts, tones (pure).
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.985Z"
fingerprint: 159977efddd0a82688eac993b33416799e52cb36b2d52ec341b1c27e99bbb45f
source:
  - path: "frontend/src/domain/deps.ts"
apis:
  - protocol: rpc
    path: "domain.deps.depsFromReport"
    description:
      zh: >
          depsFromReport 的对外入口。
          
      en: >
          Public entry depsFromReport of Dependency judgement.
          
  - protocol: rpc
    path: "domain.deps.requiredNames"
    description:
      zh: >
          requiredNames 的对外入口。
          
      en: >
          Public entry requiredNames of Dependency judgement.
          
  - protocol: rpc
    path: "domain.deps.componentTone"
    description:
      zh: >
          componentTone 的对外入口。
          
      en: >
          Public entry componentTone of Dependency judgement.
          
  - protocol: rpc
    path: "domain.deps.isMissing"
    description:
      zh: >
          isMissing 的对外入口。
          
      en: >
          Public entry isMissing of Dependency judgement.
          
  - protocol: rpc
    path: "domain.deps.rowAction"
    description:
      zh: >
          rowAction 的对外入口。
          
      en: >
          Public entry rowAction of Dependency judgement.
          
  - protocol: rpc
    path: "domain.deps.summarizeDeps"
    description:
      zh: >
          summarizeDeps 的对外入口。
          
      en: >
          Public entry summarizeDeps of Dependency judgement.
          
---
