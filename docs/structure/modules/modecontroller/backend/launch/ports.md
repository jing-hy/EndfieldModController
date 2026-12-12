---
uid: 8b2d40c1
id: modecontroller.backend.launch.ports
parent: modecontroller.backend.launch
tags: [launch, usecases]
name: {zh: "启动端口声明", en: "Launch Port Declarations"}
description:
  zh: >
      用例层声明的端口 Protocol：进程（查/收/拉起）、环境（环境变量/版本形态/提权/平台）、文件（建目录/staging/ReShade 底座/依赖）、第三方（XXMI/EFMI/注入库/净化/完整性）、观测（日志/阶段/快照/时间线/监视）。
      
  en: >
      Protocols declared by the use case: processes, environment, files, third-party components and observation.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.539Z"
fingerprint: b3e2b219c8b5c101a75aa7d7ae65dbb8a5bc95ca0ffeb8828f424bfd1090e4e3
source:
  - path: "endfieldmodcontroller/usecases/ports.py"
    line: 1
    end_line: 105
apis:
  - protocol: rpc
    path: "launch.ports.Processes"
    description:
      zh: >
          Processes
          
      en: >
          Processes
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "端口签名用配置模型", en: "Uses the config model"}
---

领域声明、接口实现、组合根注入：这三件事的「声明」就在这里。
