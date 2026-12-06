---
uid: c02a0008
id: modecontroller.backend.download.net.parts
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "续传记录", en: "Resume Records"}
description:
  zh: >
      哪些块已经下完的那份旁路记录：存在就等于没下完，清除等于块齐了；还有「把这个目标的全部续传产物删掉」。
      
  en: >
      The sidecar that records finished blocks: its presence means unfinished, clearing it means complete, plus wiping every resume artefact of a target.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.228Z"
fingerprint: c6528281726f11ea2940487af1dded744f27185602e896a35d39d3b6d87747bf
source:
  - path: "endfieldmodcontroller/net/parts.py"
    line: 1
    end_line: 84
apis: []
---
