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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 5ff5b19aef0e7755235f1a215391fd5ccc3953e5c65399bfc6ad12950629d9bc
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/dlss5_runtime.py"
    line: 1
    end_line: 321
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
