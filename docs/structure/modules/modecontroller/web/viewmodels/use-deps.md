---
uid: 26afd64e
id: modecontroller.web.viewmodels.use-deps
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "依赖页编排", en: "Dependency flow"}
description:
  zh: >
      1200ms 轮询、六个入口的动作、失败重试与文案。
      
  en: >
      Polling, six actions, retry.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: d540a3290a749c6b5b1d28faccca858dbc03a8107a6b7fe7c51c3c34bdd0371f
source:
  - path: "frontend/src/viewmodels/useDeps.ts"
    line: 1
    end_line: 198
apis:
  - protocol: rpc
    path: "viewmodels.useDeps.useDeps"
    description:
      zh: >
          useDeps 的对外入口。
          
      en: >
          Public entry useDeps of Dependency flow.
          
deps:
  - kind: call
    to: modecontroller.web.domain.deps
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.viewmodels.use-mod-download-watch
    label: {zh: "挂下载边沿提醒", en: "Watches download edges"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
