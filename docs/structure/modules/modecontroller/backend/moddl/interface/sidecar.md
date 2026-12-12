---
uid: c9f01613
id: modecontroller.backend.moddl.interface.sidecar
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "下载信息侧车", en: "Download Info Sidecar"}
description:
  zh: >
      往 Mod 自己的文件夹写「从哪下的、什么时候下的」（中文键、给人看）。
      
  en: >
      Write a human-readable download-info sidecar into the mod folder.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddownload/sidecar.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.sidecar.write_download_info"
    description:
      zh: >
          写侧车。
          
      en: >
          Write the sidecar.
          
---
