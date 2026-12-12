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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.609Z"
fingerprint: b824b30d8ca929c861afc038a28ee1e41b178ea96c3ab582a10551d66bd58911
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
