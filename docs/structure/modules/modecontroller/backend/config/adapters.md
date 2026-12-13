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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
fingerprint: edd51089db5ebe06aae52d5339e44211f9f3647c7f3d106f6a181ebee14b9c20
source:
  - path: "endfieldmodcontroller/adapters/config_ports.py"
    line: 1
    end_line: 190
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
    to: modecontroller.backend.launch.efmi-layout
    label: {zh: "读 XXMI 的 importer_folder", en: "Reads importer_folder"}
---
