---
uid: b1d0b002
id: modecontroller.backend.activation.plan-deps
parent: modecontroller.backend.activation
tags: [deps]
name: {zh: "依赖规划与去重", en: "Dependency Planning"}
description:
  zh: >
      给每个需要的依赖只挑一份：内部 _deps 与外部哪侧优先、同侧多份只留最后安装的、跳过已知有害的依赖，并把选中结果与被屏蔽的候选（带原因）都记下来。
      
  en: >
      Pick exactly one copy of each needed dependency: internal (_deps) vs external preference, only-one-instance rule from the author's warning, keep the last installed within a side, skip known-bad dependencies, and record both the choices and what was blocked with a reason.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.976Z"
fingerprint: 518927801cbd3245ddd89278a488a10fa2a7d4b3131547488d0d8c1adac05c59
source:
  - path: "endfieldmodcontroller/activation.py"
    line: 90
    end_line: 185
  - path: "endfieldmodcontroller/activation.py"
    line: 188
    end_line: 207
apis:
  - protocol: rpc
    path: "plan_dependencies"
    description:
      zh: >
          给每个需要的依赖只挑一份（内部/外部哪侧优先、同侧取最后安装的、跳过已知有害的）。
          
      en: >
          Choose exactly one copy of each needed dependency (internal vs external, latest within a side, skip known-bad).
          
  - protocol: rpc
    path: "dependency_note"
    description:
      zh: >
          把规划结果翻成运维读的三行日志：依赖启用 / 去重屏蔽及原因 / 缺失。
          
      en: >
          Turn the plan into the three log lines operators read: enabled / deduped-and-why / missing.
          
deps:
  - kind: reference
    to: modecontroller.backend.library.usecases.deps
    label: {zh: "用依赖 key 判据", en: "Uses dependency keys"}
  - kind: call
    to: modecontroller.backend.library.usecases.classify
    label: {zh: "调用其函数", en: "Calls its functions"}
---
