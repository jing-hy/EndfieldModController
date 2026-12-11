---
uid: d1a5010a
id: modecontroller.backend.dlss5.usecases.state
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "组件在位状态", en: "Component State"}
description:
  zh: >
      逐组件在位状态、依赖页报告、可下载文件名集合；可选运行库缺失不算必须补，Lite 下全为空。
      
  en: >
      Per-component state, the deps-page report and the downloadable-name set. A missing optional runtime is never needed; Lite reports nothing.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.340Z"
fingerprint: d78d5615de733f62fdc63213ebc60a713af9c8ddc9a998b2d075ecd6c4e58cd7
source:
  - path: "endfieldmodcontroller/usecases/dlss5/state.py"
    line: 1
    end_line: 73
apis:
  - protocol: rpc
    path: "component_state"
    description:
      zh: >
          单个组件的在位状态。
          
      en: >
          Presence state of one component.
          
  - protocol: rpc
    path: "component_report"
    description:
      zh: >
          依赖页用：逐组件在位状态。
          
      en: >
          Deps page: per-component state.
          
  - protocol: rpc
    path: "downloadable_file_names"
    description:
      zh: >
          能联网补的文件名集合（给自检引导用）。
          
      en: >
          File names that can be fetched online, used by self-check guidance.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases.catalog
    label: {zh: "清单", en: "Catalog"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.ports
    label: {zh: "端口", en: "Ports"}
---
