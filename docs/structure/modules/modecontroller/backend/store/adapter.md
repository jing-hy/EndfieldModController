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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.580Z"
fingerprint: 8208ae4557f38ed32b84742ca38b72a47694d0c0fe22e585b9bac5679830de6f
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
