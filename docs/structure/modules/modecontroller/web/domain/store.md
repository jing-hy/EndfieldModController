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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.990Z"
fingerprint: 0812d37b8d6ad7ab9b592f59bfd23f22fee00db176183a3294a7f4a0cf2dd646
source:
  - path: "frontend/src/domain/store.ts"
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
