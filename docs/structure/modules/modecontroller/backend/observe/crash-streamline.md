---
uid: d54d211d
id: modecontroller.backend.observe.crash-streamline
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "Streamline / NGX server manifest 损坏：判据与自动替换。", en: "Streamline Manifest Observations"}
description:
  zh: >
      Streamline / NGX server manifest 损坏：判据与自动替换。
      
  en: >
      Detects parseServerManifest errors, finds broken NGX manifests and completes the automatic replacement.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.513Z"
fingerprint: 2ce2e66f68956d93e37e5ab3bfce8424a239629d71d686a1a19287bc32ab2f9a
source:
  - path: "endfieldmodcontroller/crash/streamline.py"
    line: 1
    end_line: 154
apis:
  - protocol: rpc
    path: "streamline_manifest_broken"
    description:
      zh: >
          streamline_manifest_broken
          
      en: >
          streamline_manifest_broken
          
  - protocol: rpc
    path: "repair_streamline_manifest"
    description:
      zh: >
          repair_streamline_manifest
          
      en: >
          repair_streamline_manifest
          
deps:
  - kind: reference
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "用路径推导", en: "用路径推导"}
---
