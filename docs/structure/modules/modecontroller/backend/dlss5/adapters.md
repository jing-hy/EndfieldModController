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
      
revision: 193cf88231ac4ae15456380727a9760696d86823
updated_at: "2026-12-06T16:00:39.679Z"
fingerprint: 065bfdaa6d2591a5ae00f50f6638d5cb19c175aa05b04545da6938863dc38df2
source:
  - path: "endfieldmodcontroller/adapters/dlss5_ports.py"
    line: 1
    end_line: 165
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
