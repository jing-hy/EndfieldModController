---
uid: b1d13008
id: modecontroller.web.deps
parent: modecontroller.web
tags: [deps]
name: {zh: "依赖页", en: "Dependency Page"}
description:
  zh: >
      依赖页（Vue）：组件状态列表（读 dependency_report.manifest）、进度条与日志轮询、一键安装/更新。
      
  en: >
      Dependencies page (Vue): component list from dependency_report.manifest with progress polling and one-click update.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.084Z"
fingerprint: 9b23b34b34b9b5dc350ce9faf56299923c8cebdd2c31c12c5ed6008d56d9575b
source:
  - path: "frontend/src/pages/DepsPage.vue"
    line: 1
    end_line: 690
deps:
  - kind: call
    to: modecontroller.backend.api.deps
    label: {zh: "驱动组件更新", en: "Drives component update"}
  - kind: reference
    to: modecontroller.web.bridge
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.state
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.dialogs
    label: {zh: "导入并使用", en: "Imports and uses"}
---
