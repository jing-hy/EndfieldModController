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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.517Z"
fingerprint: 036eb7cd487001d1b971657c8b86d451bb910ab4a442027f54fde3728345967a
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
