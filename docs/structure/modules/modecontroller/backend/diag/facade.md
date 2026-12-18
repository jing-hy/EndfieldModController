---
uid: 5af99be6
id: modecontroller.backend.diag.facade
parent: modecontroller.backend.diag
tags: [diagnostics]
name: {zh: "门面与组合根", en: "Facade and Composition Root"}
description:
  zh: >
      调用方与测试按 diagnostics.X 取用；只剩 re-export 与端口注入。
      
  en: >
      调用方与测试按 diagnostics.X 取用；只剩 re-export 与端口注入。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.684Z"
fingerprint: 1de071aeae3661159a53b969fe97caf56a884c410f7cca9bcca4069e431c9621
source:
  - path: "endfieldmodcontroller/diagnostics.py"
    line: 1
    end_line: 446
apis:
  - protocol: rpc
    path: "diag.facade.logs_dir"
    description:
      zh: >
          对外接口 logs_dir
          
      en: >
          Public entry logs_dir
          
  - protocol: rpc
    path: "diag.facade.session_log_path"
    description:
      zh: >
          对外接口 session_log_path
          
      en: >
          Public entry session_log_path
          
  - protocol: rpc
    path: "diag.facade.daily_log_path"
    description:
      zh: >
          对外接口 daily_log_path
          
      en: >
          Public entry daily_log_path
          
---
