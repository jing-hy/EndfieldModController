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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 3e44c932bf29b3e9f27f583fb34cb1a31bc7d85769822a7fcd2670017f8e9410
source:
  - path: "endfieldmodcontroller/usecases/appupdate/apply.py"
    line: 1
    end_line: 180
apis:
  - protocol: rpc
    path: "appupdate.apply.apply"
    description:
      zh: >
          替换执行体。
          
      en: >
          The replacement body.
          
---
