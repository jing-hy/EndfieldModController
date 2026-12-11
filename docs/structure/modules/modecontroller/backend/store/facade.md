---
uid: 5f0ab001
id: modecontroller.backend.store.facade
parent: modecontroller.backend.store
tags: [store, gamebanana]
name: {zh: "商城门面与组合根", en: "Store Facade"}
description:
  zh: >
      对外唯一入口：把五个端口装好交给用例层，并保留拆包前的旧名字与常量，让接口层、角色头像与测试的写法不用改。本地图片服务、6 路并发闸门与索引锁都以同一对象转出。
      
  en: >
      The only public entry: builds the five ports, hands work to the use cases, and keeps pre-split names and constants so the API layer, avatar downloads and tests keep working. The shared image server, six-slot gate and index lock are re-exported as the same objects.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.523Z"
fingerprint: 559cd61068faa2cf13e1acc4072b6de61da1bcbc1f7437a518620cad2e0bc260
source:
  - path: "endfieldmodcontroller/modstore.py"
    line: 1
    end_line: 191
apis: []
deps:
  - kind: call
    to: modecontroller.backend.store.usecases
    label: {zh: "编排", en: "Use cases"}
  - kind: call
    to: modecontroller.backend.store.adapter
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: reference
    to: modecontroller.backend.store.interface.images
    label: {zh: "共享图片服务与闸门", en: "Shared image server and gate"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "常量兼容面", en: "Constant compatibility surface"}
---
