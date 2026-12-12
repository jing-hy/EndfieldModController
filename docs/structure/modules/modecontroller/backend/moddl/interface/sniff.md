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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.551Z"
fingerprint: 8c15ee85b341892510ed3aba9343b0c494256caad9bfcfcb502c92e443944c5b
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
