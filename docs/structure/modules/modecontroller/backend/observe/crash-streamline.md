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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.558Z"
fingerprint: 4c04cd3966176c6ebf188bddb44073b50de97bd778563b2d64b100ea7c5b1e96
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
