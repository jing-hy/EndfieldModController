---
uid: 616ff44d
id: modecontroller.backend.shell.interface.single-instance
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "单实例原语", en: "Single-Instance Primitives"}
description:
  zh: >
      锁文件读写、进程指纹（exe 全路径+创建时间）、PID 存活、本程序窗口枚举、结束已确认的残骸进程。
      
  en: >
      锁文件读写、进程指纹（exe 全路径+创建时间）、PID 存活、本程序窗口枚举、结束已确认的残骸进程。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.578Z"
fingerprint: f0043c5b966038904dc8f358a8b54d96faf32b9daff939826313018f17522738
source:
  - path: "endfieldmodcontroller/shell/single_instance.py"
apis:
  - protocol: rpc
    path: "shell.single_instance.process_fingerprint"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "shell.single_instance.our_windows"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
