---
uid: d1a5010e
id: modecontroller.backend.dlss5.adapters
parent: modecontroller.backend.dlss5
tags: [dlss5]
name: {zh: "组件端口实现", en: "Component Port Adapters"}
description:
  zh: >
      七个端口的薄转发：每个方法一行、零判断，转发走模块属性（测试按接口层模块打桩才生效）。
      
  en: >
      Thin forwarding for the seven ports: one line per method, no decisions, via module attributes so interface-layer patches keep working.
      
revision: 568e83c7d3f2aa032719acbd84f7e677561c25ea
updated_at: "2026-12-06T16:03:46.518Z"
fingerprint: 54f8ef788cac6c7094dd7f183d3e990114e6a9de8c8a046355cfe64da9879162
source:
  - path: "endfieldmodcontroller/adapters/dlss5_ports.py"
    line: 1
    end_line: 166
apis:
  - protocol: rpc
    path: "build_ports"
    description:
      zh: >
          造一组端口实现（组合根用）。
          
      en: >
          Builds the port set used by the composition root.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.interface
    label: {zh: "接口层原语", en: "Interface primitives"}
  - kind: call
    to: modecontroller.backend.components.download
    label: {zh: "批量重试", en: "Batch retry"}
  - kind: call
    to: modecontroller.backend.config.edition
    label: {zh: "版本形态", en: "Edition"}
---
