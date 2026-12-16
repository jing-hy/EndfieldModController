---
uid: c024a977
id: modecontroller.backend.sbm.usecases.deploy
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "部署（唯一入口）", en: "Deployment (Single Entry)"}
description:
  zh: >
      把 sbm.dll 放到游戏目录 plugin 下：内容相同不重写，换前必须先备份。
      
  en: >
      Place sbm.dll under the game plugin folder: skip identical content and always back up before replacing.
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T15:43:48.262Z"
fingerprint: 7b31a8d878a595cd4ae15f0a561c029c56a3115c5e4f5324971c170de8d842f2
source:
  - path: "endfieldmodcontroller/usecases/sbm/deploy.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.deploy.ensure_all"
    description:
      zh: >
          唯一部署入口。
          
      en: >
          The single deploy entry.
          
---
