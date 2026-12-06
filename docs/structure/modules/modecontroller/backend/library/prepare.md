---
uid: b1d0a00d
id: modecontroller.backend.library.prepare
parent: modecontroller.backend.library
tags: [legacy]
name: {zh: "运行时准备（PoC 路径）", en: "Prepare Runtime (PoC Path)"}
description:
  zh: >
      早期 PoC 与脚本用的端到端便捷入口：一次调用完成扫库、可选补丁与控制器产物生成。
      
  en: >
      Legacy end-to-end convenience path used by the early PoC and by scripts: scan a library, optionally patch, and generate the controller files in one call.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.241Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2788
    end_line: 2835
apis:
  - protocol: rpc
    path: "prepare_runtime"
    description:
      zh: >
          早期 PoC 与脚本用的端到端便捷入口（扫库 → 可选补丁 → 生成控制器产物）。
          
      en: >
          Legacy end-to-end convenience call (scan → optional patch → generate controller files).
          
deps:
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "扫描库", en: "Scans the library"}
  - kind: call
    to: modecontroller.backend.library.controller
    label: {zh: "生成产物", en: "Generates artifacts"}
  - kind: call
    to: modecontroller.backend.library.deps-detect
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.hotkey
    label: {zh: "调用其函数", en: "Calls its functions"}
---
