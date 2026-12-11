---
uid: 534c0724
id: modecontroller.backend.shell.adapters
parent: modecontroller.backend.shell
tags: [shell]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把 14 个端口逐个薄转发：文件与进程走 shell/，既有能力走 api / launcher / diagnostics / ui_automation 等门面；旧名一律经 app 门面取，保证按 app.xxx 打桩继续生效。零判断。
      
  en: >
      把 14 个端口逐个薄转发：文件与进程走 shell/，既有能力走 api / launcher / diagnostics / ui_automation 等门面；旧名一律经 app 门面取，保证按 app.xxx 打桩继续生效。零判断。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:20:31.534Z"
fingerprint: 73dd889a3602d23f85534c1ad26bc800b1af7df1fa8502dda7cfafcaf72bff9b
source:
  - path: "endfieldmodcontroller/adapters/app_ports.py"
apis:
  - protocol: rpc
    path: "app.ports.build"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.shell.interface.paths
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.interface.single-instance
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.interface.temp
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.interface.webview
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.interface.desktop
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.interface.runtime
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
