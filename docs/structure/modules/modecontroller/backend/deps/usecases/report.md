---
uid: 65b30bea
id: modecontroller.backend.deps.usecases.report
parent: modecontroller.backend.deps.usecases
tags: [refactor-v2]
name: {zh: "依赖报告", en: "Dependency Report"}
description:
  zh: >
      逐项 present/required/needed/status + 清单外未声明项；经端口问库域。
      
  en: >
      Per-item present/required/needed/status plus undeclared names; library queries go through ports.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.494Z"
fingerprint: daaa5cac0ba44125451df8ca5daa000c81c5e04d8a1d6ad45b648896241a82a6
source:
  - path: "endfieldmodcontroller/usecases/deps/report.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.report.dependency_report"
    description:
      zh: >
          生成依赖报告。
          
      en: >
          Build the dependency report.
          
---
