---
uid: 901a8a7e
id: modecontroller.backend.reshade.adapter
parent: modecontroller.backend.reshade
tags: [reshade]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把用例层声明的四个端口逐个薄转发到接口层：文件、布局、本机环境、留痕。零判断，参数与异常与拆包前一一对应。
      
  en: >
      Thinly forwards the four ports declared by the use-case layer: files, layout, machine environment, logging. No decisions; parameters and exceptions match the pre-split code.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.968Z"
fingerprint: b51852a8126d5e6017b7edcd09c45b8cb554495ff73bb57a529e195a3b9d8cf6
source:
  - path: "endfieldmodcontroller/adapters/reshade_ports.py"
    line: 1
    end_line: 174
apis:
  - protocol: rpc
    path: "reshade.adapter.ReShadePorts"
    description:
      zh: >
          ReShadePorts
          
      en: >
          ReShadePorts
          
deps:
  - kind: reference
    to: modecontroller.backend.reshade.interface.files
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.layout
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.edition
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library
    label: {zh: "导入并使用", en: "Imports and uses"}
---
