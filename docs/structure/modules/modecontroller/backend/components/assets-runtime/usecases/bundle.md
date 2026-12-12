---
uid: e3284739
id: modecontroller.backend.components.assets-runtime.usecases.bundle
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产包获取", en: "Orchestrate"}
description:
  zh: >
      本地没有任何一组的资产时，从本仓库 Release 拉一次 assets-bundle.zip：网页优先、失败才打 API，API 的 digest 用来防镜像调包，下载走多线器，解包复用安全解包。判据是“每一组都得有来源”，并带 24 小时节流戳；Lite 只取自己那份资产包。
      
  en: >
      Fetches assets-bundle.zip from this repository's Release when no group has a source: web route first, API only on failure, the API digest used to detect mirror tampering, download through the multi-line downloader with safe extraction. The trigger is every group needing a source, throttled for 24 hours; Lite takes only its own bundle.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.500Z"
fingerprint: 185eba1b908e1f1291a8de2e49863479f95d42367e7635bc12b08a15648043b7
source:
  - path: "endfieldmodcontroller/usecases/assets/bundle.py"
    line: 1
    end_line: 131
apis:
  - protocol: rpc
    path: "fetch_bundle"
    description:
      zh: >
          下载并解出资产包（带节流与重试）
          
      en: >
          Downloads and extracts the bundle with throttling and retries
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
