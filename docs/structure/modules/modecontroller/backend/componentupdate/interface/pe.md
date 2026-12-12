---
uid: be6b5e11
id: modecontroller.backend.componentupdate.interface.pe
parent: modecontroller.backend.componentupdate.interface
tags: [refactor-v2]
name: {zh: "PE 版本读取", en: "PE Version Reading"}
description:
  zh: >
      读 exe/dll 的文件版本资源（自检与 DLSS5 复用这一份）。
      
  en: >
      Read the PE file-version resource; self-check and DLSS5 reuse this single copy.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.504Z"
fingerprint: d6a646fbf2cfe30a33092b7f1de6ec51171ef3807cca3e2893f92df6ee8937c4
source:
  - path: "endfieldmodcontroller/componentupdate/pe.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.pe.file_version"
    description:
      zh: >
          读文件版本。
          
      en: >
          Read the file version.
          
---
