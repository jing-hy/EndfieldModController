---
uid: c67df02a
id: modecontroller.backend.appupdate.interface.runtime-env
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "运行环境", en: "Runtime Environment"}
description:
  zh: >
      是否打包运行、当前 exe 路径、清掉 PyInstaller 临时环境变量、拉起脚本宿主。
      
  en: >
      Whether frozen, the exe path, clearing PyInstaller env vars and launching the script host.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.488Z"
fingerprint: 01f93d5bbbac5c1b7f0fccda55c6b541a0a8261f3716278c0563045258725a75
source:
  - path: "endfieldmodcontroller/appupdate/runtime_env.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.runtime-env.is_frozen"
    description:
      zh: >
          是否打包运行。
          
      en: >
          Whether running frozen.
          
  - protocol: rpc
    path: "appupdate.runtime-env.executable_path"
    description:
      zh: >
          当前 exe 路径。
          
      en: >
          Current exe path.
          
---
