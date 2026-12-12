---
uid: 5f0ab004
id: modecontroller.backend.store.adapter
parent: modecontroller.backend.store
tags: [store, gamebanana]
name: {zh: "商城端口实现", en: "Store Port Adapters"}
description:
  zh: >
      把五个端口的每个方法薄转发到接口层（请求、缓存读写、图片、角色别名、后台线程），零判断；打桩点因此都留在接口层。
      
  en: >
      Thinly forwards every port method to the interface layer (requests, cache IO, images, aliases, background threads) with no decisions; patch points therefore stay in the interface layer.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.846Z"
fingerprint: 6c8ab58abe53e196b3057d304b81dbd824843a5b335cd74f71857d9dbedd13eb
source:
  - path: "endfieldmodcontroller/adapters/store_ports.py"
    line: 1
    end_line: 94
apis:
  - protocol: rpc
    path: "store.adapter.StorePorts"
    description:
      zh: >
          StorePorts
          
      en: >
          StorePorts
          
deps:
  - kind: call
    to: modecontroller.backend.store.interface.http
    label: {zh: "请求", en: "Requests"}
  - kind: call
    to: modecontroller.backend.store.interface.images
    label: {zh: "图片", en: "Images"}
  - kind: reference
    to: modecontroller.backend.store.interface.paths
    label: {zh: "缓存路径", en: "Cache paths"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "默认超时", en: "Default timeout"}
---
