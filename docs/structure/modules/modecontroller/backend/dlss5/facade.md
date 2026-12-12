---
uid: d1a5010f
id: modecontroller.backend.dlss5.facade
parent: modecontroller.backend.dlss5
tags: [dlss5]
name: {zh: "组件门面与组合根", en: "Components Facade"}
description:
  zh: >
      对外就这一个入口：装好七个端口交给用例层，并保留合并前的旧名字，让五个调用方与五个测试文件的写法不用改。
      
  en: >
      The single public entry: builds the seven ports, hands work to the use cases, and keeps pre-merge names so five callers and five test files keep working.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.720Z"
fingerprint: 7659893b00b15e0d2586344342b71720058ebbfbbd23d9e0f24612566bf27147
source:
  - path: "endfieldmodcontroller/dlss5_fetcher.py"
    line: 1
    end_line: 163
apis:
  - protocol: rpc
    path: "install"
    description:
      zh: >
          安装单个组件（门面保留的公开入口）。
          
      en: >
          Installs one component (the facade's public entry).
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases
    label: {zh: "编排", en: "Use cases"}
  - kind: call
    to: modecontroller.backend.dlss5.adapters
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: call
    to: modecontroller.backend.dlss5.interface
    label: {zh: "原语再导出", en: "Re-exports primitives"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.state
    to_api: "rpc:component_report"
    label: {zh: "逐组件状态", en: "Per-component state"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.versions
    to_api: "rpc:check_updates"
    label: {zh: "检查更新", en: "Update check"}
---
