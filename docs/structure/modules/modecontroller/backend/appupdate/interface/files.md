---
uid: 34d79f53
id: modecontroller.backend.appupdate.interface.files
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "更新目录与缓存", en: "Update Folder and Cache"}
description:
  zh: >
      检查缓存、安装记录、残留清理、复制待替换副本、从 URL 取名。
      
  en: >
      Check cache, install record, stale cleanup, pending copy and URL basenames.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.488Z"
fingerprint: 2ba34ad1b80d44177b1e7a9fc9b7ce7e32e6ad7462948d501eb87298015e8334
source:
  - path: "endfieldmodcontroller/appupdate/files.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.files.read_cache"
    description:
      zh: >
          读检查缓存。
          
      en: >
          Read the cached check.
          
  - protocol: rpc
    path: "appupdate.files.write_cache"
    description:
      zh: >
          写检查缓存。
          
      en: >
          Write the cached check.
          
---
