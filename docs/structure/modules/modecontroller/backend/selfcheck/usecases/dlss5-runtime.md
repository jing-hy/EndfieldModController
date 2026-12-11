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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.381Z"
fingerprint: a2754b2ace5df48082b4dcd6112cf1d7dfaaf8866f63687a00ecf49c57f1a062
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
