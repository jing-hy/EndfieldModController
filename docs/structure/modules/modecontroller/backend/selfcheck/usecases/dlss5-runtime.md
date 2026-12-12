---
uid: 87b35761
id: modecontroller.backend.selfcheck.usecases.dlss5-runtime
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "DLSS5 运行条件", en: "DLSS5 Runtime"}
description:
  zh: >
      显卡支持、NR 架构、NGX 消费者、NR 绑定。
      
  en: >
      显卡支持、NR 架构、NGX 消费者、NR 绑定。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.833Z"
fingerprint: 58e61f2bf9f9e992f3fab47307c3befee53adf16d5be2809964177efc3c64f27
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_runtime.py"
    line: 1
    end_line: 327
apis:
  - protocol: rpc
    path: "selfcheck.dlss5runtime.checkdlss5gpusupport"
    description:
      zh: >
          对外接口 check_dlss5_gpu_support
          
      en: >
          Public entry check_dlss5_gpu_support
          
  - protocol: rpc
    path: "selfcheck.dlss5runtime.checkdlssnrarch"
    description:
      zh: >
          对外接口 check_dlssnr_arch
          
      en: >
          Public entry check_dlssnr_arch
          
  - protocol: rpc
    path: "selfcheck.dlss5runtime.checkdlss5ngxconsumer"
    description:
      zh: >
          对外接口 check_dlss5_ngx_consumer
          
      en: >
          Public entry check_dlss5_ngx_consumer
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
