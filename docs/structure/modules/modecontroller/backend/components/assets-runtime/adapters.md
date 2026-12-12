---
uid: 6d7a4d40
id: modecontroller.backend.components.assets-runtime.adapters
parent: modecontroller.backend.components.assets-runtime
tags: [issue30, assets]
name: {zh: "资产端口适配", en: "Concrete"}
description:
  zh: >
      把用例层声明的每个端口薄转发到接口层，零判断；组合根 build_ports() 就在这个文件里，进程内的整段串行锁也只在这里建一次（每次新建会让两条启动路径并发展开同一个资产）。
      
  en: >
      Thinly forwards every port declared by the use cases to the interface layer with no judgement; build_ports() lives here, and the single in-process serial lock is created exactly once here (recreating it would let two startup paths expand the same asset concurrently).
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.497Z"
fingerprint: 53182eaf70782fb1d07dcb82888074c1acd8390ef28078f3300c99b0da062bf1
source:
  - path: "endfieldmodcontroller/adapters/assets_ports.py"
    line: 1
    end_line: 257
apis:
  - protocol: rpc
    path: "assets_ports:build_ports"
    description:
      zh: >
          造一组资产端口实现（组合根）
          
      en: >
          Builds the asset port set used by the composition root
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.archives
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.clock
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.digest
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.models
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.packing
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.probes
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.roots
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.stamps
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.edition
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.fsutil
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.version
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.github
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.download
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components
    label: {zh: "调用其函数", en: "Calls its functions"}
---
