---
uid: c01a0004
id: modecontroller.backend.download.usecases.payload
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "假包判定", en: "Payload Guard"}
description:
  zh: >
      这条线路给回来的到底是不是安装包：看 Content-Type 与首字节签名，在探测那一步就判死，别等整包下完再让哈希发现。
      
  en: >
      Decides whether the returned bytes are really an installer: Content-Type plus magic bytes, judged at probe time instead of after a full download.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:49:53.123Z"
fingerprint: 0a3a64585a1c10e3e3969361c666feda67778d7aea2d532ffb3585e0ff80349d
source:
  - path: "endfieldmodcontroller/usecases/net/payload.py"
    line: 1
    end_line: 41
apis:
  - protocol: rpc
    path: "net.payload.validate_payload"
    description:
      zh: >
          这条线路返回的**是不是真安装包**？返回 `(可信, 原因)`。
      en: >
          Public entry validate_payload of Payload Guard.
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "魔数表", en: "Magic table"}
---
