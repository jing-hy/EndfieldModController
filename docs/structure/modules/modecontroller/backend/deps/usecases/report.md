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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T16:01:24.102Z"
fingerprint: a3b4633f3e6f016f6a8f9fc64dc5b6bca37d3184eaec41d7ce5129cb978cc7c9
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
