---
uid: 8279073a
id: modecontroller.backend.appupdate.usecases.apply
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "替换编排（唯一顺序）", en: "Replacement Orchestration"}
description:
  zh: >
      打包运行检查 → 选定载荷 → 过期校验 → zip 解包 → 写副本 → 写脚本 → 起脚本 → 记安装记录。
      
  en: >
      Frozen check, select payload, staleness check, unzip, copy, script, start, record.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.466Z"
fingerprint: f2bdc30b33851baf352e4ed79b85f32ba6f6aa385118d04624d0a02698d56e0a
source:
  - path: "endfieldmodcontroller/usecases/appupdate/apply.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.apply.apply"
    description:
      zh: >
          替换执行体。
          
      en: >
          The replacement body.
          
---
