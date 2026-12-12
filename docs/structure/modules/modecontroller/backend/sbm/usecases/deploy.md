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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.823Z"
fingerprint: 8e401cdfd2e454c8f733c4caece83fea90dc3d3175c8b1fa35599ff6595860aa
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
