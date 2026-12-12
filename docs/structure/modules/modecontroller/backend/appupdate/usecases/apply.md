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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.489Z"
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
