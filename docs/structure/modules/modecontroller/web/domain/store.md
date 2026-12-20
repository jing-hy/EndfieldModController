---
uid: 1df16c58
id: modecontroller.web.domain.store
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "商城判断", en: "Store judgement"}
description:
  zh: >
      R18 三档、分页补页、分类计数、时龄、图该画哪一档（纯函数）。
      
  en: >
      R18 tiers, paging, counts (pure).
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 91756d9c32cb3ec0928e1fb7fa0bb250f830be83b9aade597305493ad66f305f
source:
  - path: "frontend/src/domain/store.ts"
    line: 1
    end_line: 573
apis:
  - protocol: rpc
    path: "domain.store.NSFW_MODES"
    description:
      zh: >
          NSFW_MODES 的对外入口。
          
      en: >
          Public entry NSFW_MODES of Store judgement.
          
  - protocol: rpc
    path: "domain.store.DEFAULT_NSFW"
    description:
      zh: >
          DEFAULT_NSFW 的对外入口。
          
      en: >
          Public entry DEFAULT_NSFW of Store judgement.
          
  - protocol: rpc
    path: "domain.store.PAGE_SIZE"
    description:
      zh: >
          PAGE_SIZE 的对外入口。
          
      en: >
          Public entry PAGE_SIZE of Store judgement.
          
  - protocol: rpc
    path: "domain.store.SORTS"
    description:
      zh: >
          SORTS 的对外入口。
          
      en: >
          Public entry SORTS of Store judgement.
          
  - protocol: rpc
    path: "domain.store.parseNsfw"
    description:
      zh: >
          parseNsfw 的对外入口。
          
      en: >
          Public entry parseNsfw of Store judgement.
          
  - protocol: rpc
    path: "domain.store.resolveNsfw"
    description:
      zh: >
          resolveNsfw 的对外入口。
          
      en: >
          Public entry resolveNsfw of Store judgement.
          
---
