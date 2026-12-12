---
uid: f9688c55
id: modecontroller.backend.builtin.interface.vcruntime
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "VC++ 运行库探测", en: "VC++ Runtime Probe"}
description:
  zh: >
      读已装 VC++ 运行库版本与摘要、官方安装地址；读不到就当“不缺”，别让检查本身变成故障。
      
  en: >
      读已装 VC++ 运行库版本与摘要、官方安装地址；读不到就当“不缺”，别让检查本身变成故障。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.495Z"
fingerprint: b09cd25afeff853bce49cb1fb6146ac2fc19b5260f6732fc71157f17f02c9047
source:
  - path: "endfieldmodcontroller/builtin/vcruntime.py"
apis:
  - protocol: rpc
    path: "builtin.vcruntime.versions"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.vcruntime.summary"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
