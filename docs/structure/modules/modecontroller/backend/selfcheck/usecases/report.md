---
uid: e27d3249
id: modecontroller.backend.selfcheck.usecases.report
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "报告模型", en: "Report Model"}
description:
  zh: >
      每项自检的结果结构（项、状态、证据、可修动作）。
  en: >
      每项自检的结果结构（项、状态、证据、可修动作）。
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:44:42.133Z"
fingerprint: 2539c652ba5ab92c95dd9ad90c0c6137d37c404b9f18c618485020af1a925503
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/report.py"
    line: 1
    end_line: 55
apis:
  - protocol: rpc
    path: "selfcheck.report.Report"
    description:
      zh: >
          对外接口 Report
      en: >
          Public entry Report
---
