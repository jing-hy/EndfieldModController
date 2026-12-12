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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.703Z"
fingerprint: 6653e1e117bac3db13ec113435a6defa98ecff3d403d5996f5deba719987ffee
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
