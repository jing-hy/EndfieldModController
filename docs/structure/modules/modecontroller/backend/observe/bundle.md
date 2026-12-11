---
uid: b1d0f004
id: modecontroller.backend.observe.bundle
parent: modecontroller.backend.observe
tags: [bundle]
name: {zh: "崩溃包", en: "Crash Bundle"}
description:
  zh: >
      把现场打包给人类 / issue：把控制器日志、游戏日志、崩溃转储、事件日志片段、配置摘录与 Mods 目录树收进一个 zip，并附一份渲染好的报告 —— 因为用户只有一次反馈机会。
      
  en: >
      Package the scene for a human or an issue: copy controller logs, game logs, crash dumps, event-log slice, config excerpts and the mods tree into one zip plus a rendered report — because the user gets one shot at reporting.
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.720Z"
fingerprint: bfda4bb0966ea5491f7a67b7413622af0e21fb42a89c987c6c02ca9914ac0972
source:
  - path: "endfieldmodcontroller/usecases/crash/bundle.py"
    line: 1
    end_line: 248
apis:
  - protocol: rpc
    path: "make_bundle"
    description:
      zh: >
          make_bundle
          
      en: >
          make_bundle
          
  - protocol: rpc
    path: "latest_bundle"
    description:
      zh: >
          latest_bundle
          
      en: >
          latest_bundle
          
deps:
  - kind: call
    to: modecontroller.backend.observe.report
    label: {zh: "写报告正文", en: "Writes the report"}
  - kind: call
    to: modecontroller.backend.observe.memory
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.classify
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.inject-trace
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.evidence
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.sample
    label: {zh: "调用其函数", en: "Calls its functions"}
---
