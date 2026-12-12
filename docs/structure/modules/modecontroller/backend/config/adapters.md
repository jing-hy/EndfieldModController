---
uid: d9947b69
id: modecontroller.backend.config.adapters
parent: modecontroller.backend.config
tags: [adapters]
name: {zh: "配置端口适配器", en: "Config Port Adapters"}
description:
  zh: >
      把用例层声明的四个端口（磁盘/布局/探测/环境）薄转发到接口层，零判断。门面可以把内置 XXMI 与四个探测换成读门面当前属性的闭包 —— 三处既有测试按 config.builtin_xxmi_launcher 打桩，绕过它就会读写本仓库真实装好的内置 XXMI。
      
  en: >
      Thin forwarding of the four ports declared by the usecases (files/layout/detect/environment) to the interface layer, with no rules. The facade may swap the built-in XXMI lookup and the four detectors for closures that read the facade's current attributes, because three existing tests stub config.builtin_xxmi_launcher and bypassing it touches the real built-in XXMI.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.485Z"
fingerprint: 7d7d23f80bc8735b66005a9b4776964f312aca0f7252c35a6c98ea25c7f18dfd
source:
  - path: "endfieldmodcontroller/adapters/config_ports.py"
    line: 1
    end_line: 186
apis:
  - protocol: rpc
    path: "config_ports:build_ports"
    description:
      zh: >
          组合根造的端口集合（键带模块前缀，避免与其他模块的 build_ports 重名）
          
      en: >
          Port bundle built by the composition root
          
deps:
  - kind: call
    to: modecontroller.backend.config.files
    label: {zh: "转发读写原语", en: "Forwards read/write"}
  - kind: call
    to: modecontroller.backend.config.detect
    label: {zh: "转发探测", en: "Forwards detection"}
  - kind: call
    to: modecontroller.backend.config.roots
    label: {zh: "转发内置布局", en: "Forwards built-in layout"}
  - kind: call
    to: modecontroller.backend.config.sbm-layout
    label: {zh: "转发注入源判据", en: "Forwards source test"}
---
