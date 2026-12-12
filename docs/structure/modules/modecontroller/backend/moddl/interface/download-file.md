---
uid: 86883bb5
id: modecontroller.backend.moddl.interface.download-file
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "落盘下载", en: "On-disk Download"}
description:
  zh: >
      照传用户档位与取消，失败/卡死按既有口径清理续传产物。
      
  en: >
      Pass the user's policy and cancel through; clean partial downloads on failure or stall.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddownload/download_file.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.download-file.download"
    description:
      zh: >
          落盘下载。
          
      en: >
          Download to disk.
          
---
