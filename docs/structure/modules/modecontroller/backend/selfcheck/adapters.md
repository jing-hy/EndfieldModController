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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.755Z"
fingerprint: e7c8b88a09ea77575b76862b305035665e181b870e886dd1e445489c316e01d2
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
