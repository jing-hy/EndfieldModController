---
uid: 574e19cf
id: modecontroller.backend.activation.adapters
parent: modecontroller.backend.activation
tags: [activation]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把文件、探针、ini、安全四类端口逐个薄转发到接口层与既有门面（Mod 库的扫描/生成/侧车/用户变量、fsutil 的库安全），零判断。
      
  en: >
      把文件、探针、ini、安全四类端口逐个薄转发到接口层与既有门面（Mod 库的扫描/生成/侧车/用户变量、fsutil 的库安全），零判断。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.600Z"
fingerprint: 602e84faa81f7ca96d24c50940b3d10f7263a3d8f10813c45f0a83f93fba16bc
source:
  - path: "endfieldmodcontroller/adapters/activation_ports.py"
apis:
  - protocol: rpc
    path: "activation.ports.build"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.staging.files
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.staging.ini
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.staging.probe
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
