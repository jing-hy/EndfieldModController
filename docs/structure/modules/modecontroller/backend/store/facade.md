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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.981Z"
fingerprint: 383b3ff18beb338ed7ca99cefb41b0f9bc4d7b72db2e2967f0a927aa3ca33bee
source:
  - path: "endfieldmodcontroller/modstore.py"
    line: 1
    end_line: 191
apis:
  - protocol: rpc
    path: "modstore.normalize"
    description:
      zh: >
          把列表记录归一化成界面直接可用的形状（三个端点的字段差异在这里抹平）。
          
      en: >
          Public entry normalize of Store Facade.
          
  - protocol: rpc
    path: "modstore.chinese_character"
    description:
      zh: >
          香蕉网的英文角色名 → 中文显示名（对不上就原样返回，不猜）。
          
      en: >
          Public entry chinese_character of Store Facade.
          
  - protocol: rpc
    path: "modstore.list_mods"
    description:
      zh: >
          按游戏（可再按分类）翻页 —— 商城的"浏览全部"（**不支持排序**，排序在本地做）。
          
      en: >
          Public entry list_mods of Store Facade.
          
  - protocol: rpc
    path: "modstore.list_recent"
    description:
      zh: >
          最新 / 最近更新 —— **唯一能排序**的端点（每页固定 15，传什么都改不了）。
          
      en: >
          Public entry list_recent of Store Facade.
          
  - protocol: rpc
    path: "modstore.search"
    description:
      zh: >
          关键词搜索（空搜索词就地拒绝，不发无效请求）。
          
      en: >
          Public entry search of Store Facade.
          
  - protocol: rpc
    path: "modstore.categories"
    description:
      zh: >
          根分类 + 角色名单（商城的两个下拉框）。
          
      en: >
          Public entry categories of Store Facade.
          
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
