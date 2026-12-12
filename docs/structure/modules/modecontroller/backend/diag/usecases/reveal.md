---
uid: 0644cba9
id: modecontroller.backend.diag.usecases.reveal
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "打开放行", en: "Reveal Guard"}
description:
  zh: >
      只允许本程序目录与游戏目录、不执行任何文件。
      
  en: >
      只允许本程序目录与游戏目录、不执行任何文件。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.519Z"
fingerprint: 9713c819f336d757cdd772e8777132ae1c00bbfbed4671960419ab119cb632ce
source:
  - path: "endfieldmodcontroller/usecases/diag/reveal.py"
    line: 1
    end_line: 55
apis:
  - protocol: rpc
    path: "open_target"
    description:
      zh: >
          对外接口 open_target
          
      en: >
          Public entry open_target
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
