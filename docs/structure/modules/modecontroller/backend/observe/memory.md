---
uid: b1d0f003
id: modecontroller.backend.observe.memory
parent: modecontroller.backend.observe
tags: [memory]
name: {zh: "崩溃记忆与已验证组合", en: "Crash Memory & Proven Combos"}
description:
  zh: >
      让程序不唠叨的那份记忆：“哪套组合之前崩过”、“哪套后来证明能跑”（于是撤回警告）、“哪些冲突被一次成功运行否掉”，加上当前 staged Mod 清单与启动前风险包。
      
  en: >
      The memory that keeps the program from nagging: which mod combinations crashed before, which ones later proved they run fine (so the warning is withdrawn), and which conflicts were disproved by a successful run — plus the current staged mod list and the pre-launch risk payload.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.559Z"
fingerprint: 313a680dc47d1709b235fd892f92e30fb4615da311a5006b896eeecd0c96e1bb
source:
  - path: "endfieldmodcontroller/usecases/crash/memory.py"
    line: 1
    end_line: 144
  - path: "endfieldmodcontroller/usecases/crash/launch_failures.py"
    line: 1
    end_line: 112
  - path: "endfieldmodcontroller/usecases/crash/risks.py"
    line: 1
    end_line: 76
apis:
  - protocol: rpc
    path: "crashwatch.remember_crash"
    description:
      zh: >
          crashwatch.remember_crash
          
      en: >
          crashwatch.remember_crash
          
  - protocol: rpc
    path: "crashwatch.prelaunch_risks"
    description:
      zh: >
          crashwatch.prelaunch_risks
          
      en: >
          crashwatch.prelaunch_risks
          
  - protocol: rpc
    path: "crashwatch.record_launch_result"
    description:
      zh: >
          crashwatch.record_launch_result
          
      en: >
          crashwatch.record_launch_result
          
deps:
  - kind: call
    to: modecontroller.backend.observe.classify
    label: {zh: "用崩溃判定", en: "Uses verdict"}
  - kind: call
    to: modecontroller.backend.diag.usecases.conflicts
    label: {zh: "调用其函数", en: "Calls its functions"}
---
