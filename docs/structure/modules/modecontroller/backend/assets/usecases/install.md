---
uid: fce06cfa
id: modecontroller.backend.assets.usecases.install
parent: modecontroller.backend.assets.usecases
tags: [issue30, assets]
name: {zh: "运行库选型", en: "Select"}
description:
  zh: >
      把本机该用的那一份运行库落成目标文件（唯一落点）：随包变体走分卷解压、下载来的裸 dll 走复制，成功后记下变体与架构。一键启动、启动自检、完整性修复都只调这一处。
      
  en: >
      Places this machine's chosen runtime as the target file (the single landing point): bundled variants through volume decompression, downloaded plain dlls through a copy, recording the variant and architectures on success. One-click start, startup self-check and integrity repair call only this.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.658Z"
fingerprint: 4712ded0c37deb31c03a0f8c52aed1eeabfca441bfae2a33d1fe04e21b717f45
source:
  - path: "endfieldmodcontroller/usecases/assets/install.py"
    line: 1
    end_line: 71
apis:
  - protocol: rpc
    path: "assets:ensure_dlssnr"
    description:
      zh: >
          落位本机该用的运行库
          
      en: >
          Places the runtime this machine should use
          
deps:
  - kind: reference
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.assets.interface.models
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.assets.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
---
