---
uid: c04a0001
id: modecontroller.backend.download.facade
parent: modecontroller.backend.download
tags: [download]
name: {zh: "下载器门面与组合根", en: "Downloader Facade"}
description:
  zh: >
      对外就这一个入口：把六个端口装好交给用例层，并保留合并前的旧名字，让 40 多处调用方与测试的写法不用改。
      
  en: >
      The single public entry: builds the port set, hands work to the use cases, and keeps the pre-merge names so existing callers and tests keep working.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.000Z"
fingerprint: 8dc7a1536e397ccf546d6ca9c58d14a8fed077fa63fc6d44de5870735dce2750
source:
  - path: "endfieldmodcontroller/fastnet.py"
    line: 1
    end_line: 238
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.usecases
    label: {zh: "编排", en: "Use cases"}
  - kind: call
    to: modecontroller.backend.download.adapters
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: call
    to: modecontroller.backend.download.net
    label: {zh: "原语再导出", en: "Re-exports net"}
---
