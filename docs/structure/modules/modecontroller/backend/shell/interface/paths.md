---
uid: bfc36ea0
id: modecontroller.backend.shell.interface.paths
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "路径口径", en: "Path Conventions"}
description:
  zh: >
      只读资源根、主页面（有 Vite 产物用它否则回退）、数据根、锁文件位置。
      
  en: >
      只读资源根、主页面（有 Vite 产物用它否则回退）、数据根、锁文件位置。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.840Z"
fingerprint: 5279eebb305989cac76195fc14a0f571fcb2e93b9a71c961d6c607a9a25d700e
source:
  - path: "endfieldmodcontroller/shell/paths.py"
apis:
  - protocol: rpc
    path: "shell.paths.instance_root"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "shell.paths.index_html"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
