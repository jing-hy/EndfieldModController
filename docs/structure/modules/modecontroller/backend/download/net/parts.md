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
      
revision: bcde8d899b27721bc212fd0cd9cdfa96d9c8b586
updated_at: "2026-12-12T12:57:25.868Z"
fingerprint: 7ce03400a8fa9031a614ddc949410dc1fafaaf5049cf58b19cba739fd16f59a3
source:
  - path: "endfieldmodcontroller/net/parts.py"
    line: 1
    end_line: 84
apis:
  - protocol: rpc
    path: "net.parts.has_partial_parts"
    description:
      zh: >
          has_partial_parts 的对外入口。
          
      en: >
          Public entry has_partial_parts of Resume Records.
          
  - protocol: rpc
    path: "net.parts.discard_partial"
    description:
      zh: >
          删掉某个目标文件的全部续传产物（工作文件 + sidecar + 可能已落位的一半），返回删掉的文件。
          
      en: >
          Public entry discard_partial of Resume Records.
          
---
