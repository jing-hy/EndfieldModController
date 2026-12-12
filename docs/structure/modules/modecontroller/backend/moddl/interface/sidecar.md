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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.551Z"
fingerprint: 02847bcd91d937585d27c466ddd51cd095189a81fa9f7168fe3dc91454b679f6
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
