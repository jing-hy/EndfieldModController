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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.335Z"
fingerprint: bacc50d2901b9c255c6e10a8aca80d2ec9b137509e2235a9d6917e916ffbe183
source:
  - path: "endfieldmodcontroller/usecases/ports.py"
    line: 1
    end_line: 105
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "端口签名用配置模型", en: "Uses the config model"}
---

领域声明、接口实现、组合根注入：这三件事的「声明」就在这里。
