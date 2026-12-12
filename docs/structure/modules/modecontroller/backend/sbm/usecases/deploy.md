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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.686Z"
fingerprint: 168b48f30feeb758e8acd1ef4704ecf092dcd3aa5b0ce6833b688074dfeb6e8b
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
