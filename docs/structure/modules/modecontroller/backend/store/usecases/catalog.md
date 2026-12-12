---
uid: 5f0ab204
id: modecontroller.backend.store.usecases.catalog
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城列表与搜索", en: "Store Listings and Search"}
description:
  zh: >
      三条列表端点的参数与归一化：Mod/Index 只能翻页（不许带排序）、Subfeed 唯一能排序但每页固定 15、Search 只能用 _idGameRow 且搜索词不能为空。
      
  en: >
      Parameters and normalisation for the three listing endpoints: Mod/Index pages only (never sorts), Subfeed is the only sortable one but fixed at 15, Search must use _idGameRow and a non-empty query.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.582Z"
fingerprint: 9252552fae99fb578130e7312a3aeb28e1ca63200816f91e6dcffe9f0fb61acf
source:
  - path: "endfieldmodcontroller/usecases/store/catalog.py"
    line: 1
    end_line: 104
apis:
  - protocol: http
    method: GET
    path: "/apiv11/Mod/Index"
    description:
      zh: >
          分页拉取 Mod 列表（不支持排序，每页上限 50）
          
      en: >
          Paged mod list (no sorting, max 50 per page)
          
  - protocol: http
    method: GET
    path: "/apiv11/Game/21842/Subfeed"
    description:
      zh: >
          按更新/发布排序的列表（每页固定 15）
          
      en: >
          Sorted listing (fixed 15 per page)
          
  - protocol: http
    method: GET
    path: "/apiv11/Util/Search/Results"
    description:
      zh: >
          按名称或作者搜索
          
      en: >
          Search by name or author
          
deps:
  - kind: call
    to: modecontroller.backend.store.usecases.ports
    label: {zh: "发请求", en: "Via ports"}
  - kind: call
    to: modecontroller.backend.store.usecases.records
    label: {zh: "归一化", en: "Normalise"}
  - kind: call
    to: modecontroller.backend.store.usecases.names
    label: {zh: "角色名", en: "Character names"}
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "端点常量", en: "Endpoint constants"}
  - kind: reference
    to: modecontroller.backend.store.interface.errors
    label: {zh: "空搜索词拒绝", en: "Empty query rejection"}
---
