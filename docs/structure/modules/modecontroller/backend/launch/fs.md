---
uid: b7c29ef7
id: modecontroller.backend.launch.fs
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "磁盘原语", en: "Disk Primitives"}
description:
  zh: >
      磁盘原语：按内容拷贝、原子写 ini、不冲突的备份名。
      
  en: >
      Disk primitives: content-aware copy, atomic ini write, non-clobbering backup names.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:00.829Z"
fingerprint: 6dce65d01766794756790e4e075ce516b951f8fa7ba9c424b19d61b7a74f7651
source:
  - path: "endfieldmodcontroller/launch/fs.py"
    line: 1
    end_line: 84
apis:
  - protocol: file
    path: "fs"
    description:
      zh: >
          纯数据/配置：磁盘原语；没有可调用入口，值直接从这里取。
      en: >
          Pure data or configuration (Disk Primitives); nothing callable, values are read directly.
---
