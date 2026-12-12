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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.727Z"
fingerprint: 8dc7a1536e397ccf546d6ca9c58d14a8fed077fa63fc6d44de5870735dce2750
source:
  - path: "endfieldmodcontroller/fastnet.py"
    line: 1
    end_line: 238
apis:
  - protocol: rpc
    path: "download.facade.download"
    description:
      zh: >
          下载一个文件：慢/抖时临时上并发，直连不通时换镜像线路。
          
      en: >
          Download one file, temporarily raising concurrency and switching mirrors when the link is slow.
          
  - protocol: rpc
    path: "download.facade.fetch_text"
    description:
      zh: >
          抓一段网页文本（解析上游清单用）。
          
      en: >
          Fetch a page as text for upstream manifests.
          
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
