---
uid: "98979e14"
id: modecontroller.backend.selfcheck.adapters
parent: modecontroller.backend.selfcheck
tags: [selfcheck]
name: {zh: "端口实现", en: "Port Implementation"}
description:
  zh: >
      把领域声明的 89 个端口方法薄转发到 selfcheck/* 与各域门面，零判断。
      
  en: >
      把领域声明的 89 个端口方法薄转发到 selfcheck/* 与各域门面，零判断。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.572Z"
fingerprint: ab9f610b343b6ba129041a89e592641fe92512688373d33f871427bdc79e7ea8
source:
  - path: "endfieldmodcontroller/adapters/selfcheck_ports.py"
    line: 1
    end_line: 404
apis:
  - protocol: rpc
    path: "selfcheck.selfcheckports.SelfCheckPorts"
    description:
      zh: >
          对外接口 SelfCheckPorts
          
      en: >
          Public entry SelfCheckPorts
          
  - protocol: rpc
    path: "selfcheck.selfcheckports.buildports"
    description:
      zh: >
          对外接口 build_ports
          
      en: >
          Public entry build_ports
          
  - protocol: rpc
    path: "selfcheck.selfcheckports.FilesAdapter"
    description:
      zh: >
          对外接口 FilesAdapter
          
      en: >
          Public entry FilesAdapter
          
---
