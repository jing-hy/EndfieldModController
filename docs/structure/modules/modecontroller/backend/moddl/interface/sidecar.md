---
uid: c9f01613
id: modecontroller.backend.moddl.interface.sidecar
parent: modecontroller.backend.moddl.interface
tags: [refactor-v2]
name: {zh: "下载信息侧车", en: "Download Info Sidecar"}
description:
  zh: >
      往 Mod 自己的文件夹写「从哪下的、什么时候下的」（中文键、给人看）。
      
  en: >
      Write a human-readable download-info sidecar into the mod folder.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.772Z"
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
