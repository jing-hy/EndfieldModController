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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.947Z"
fingerprint: cf7592a93bc003a324898b661c99e99f16e7c74d962355be15ed21db506f3c85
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
