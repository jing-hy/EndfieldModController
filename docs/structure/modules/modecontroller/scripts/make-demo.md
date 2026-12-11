---
uid: b1d14010
id: modecontroller.scripts.make-demo
parent: modecontroller.scripts
tags: [demo]
name: {zh: "生成演示数据", en: "Make Demo Data"}
description:
  zh: >
      造一份演示用的库与配置，好在没装游戏的机器上把整套界面跑一遍 —— 截图与“空状态”路径测试都靠它。
      
  en: >
      Produce a demo library and config so the whole UI can be exercised on a machine with no game installed — used to capture screenshots and to test the empty-state paths.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.364Z"
fingerprint: f9eb14726711f9b336760e078e358dbb98b237ca057d693903e0a300dc12b7c8
source:
  - path: "scripts/make_demo.py"
    line: 1
    end_line: 106
apis:
  - protocol: rpc
    path: "scripts.make_demo"
    description:
      zh: >
          造一份演示库与配置，好在没装游戏的机器上把整套界面跑一遍。
          
      en: >
          Produce a demo library and config so the whole UI can be exercised on a machine with no game installed.
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
