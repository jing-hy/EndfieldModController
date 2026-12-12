---
uid: "35446184"
id: modecontroller.backend.moddl.interface.sniff
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "容器格式嗅探", en: "Container Sniffing"}
description:
  zh: >
      读文件头认 RAR4/RAR5/ZIP/7z/gz；只加后缀、不动内容。
      
  en: >
      Detect RAR4/RAR5/ZIP/7z/gz from the header and only rename the suffix.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddownload/sniff.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.sniff.sniff_suffix"
    description:
      zh: >
          认格式。
          
      en: >
          Detect the format.
          
---
