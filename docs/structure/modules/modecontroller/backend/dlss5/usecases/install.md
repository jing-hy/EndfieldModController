---
uid: d1a5010c
id: modecontroller.backend.dlss5.usecases.install
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "四个安装器", en: "Installers"}
description:
  zh: >
      ReShade 底座 / DLSS5-Feeder / iMMERSE / 运行库变体的安装顺序：查离线或上游 → 已最新就退出 → 下载解包挑成员 → 校验 → 原子替换 → 记 marker。
      
  en: >
      Install sequencing for the ReShade base, the feeder, iMMERSE and the runtime variant: offline or upstream check, early exit when current, download and unpack, verify, atomic replace, marker write.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.505Z"
fingerprint: 54682cfd1624ae97ed4eaa3cdb6674c831ec7cf2284b6623ffdb13338021fe06
source:
  - path: "endfieldmodcontroller/usecases/dlss5/install.py"
    line: 1
    end_line: 306
apis:
  - protocol: rpc
    path: "install_reshade_base"
    description:
      zh: >
          安装 ReShade 底座（d3d12.dll）。
          
      en: >
          Installs the ReShade base (d3d12.dll).
          
  - protocol: rpc
    path: "install_dlss5_feed"
    description:
      zh: >
          安装 DLSS5-Feeder（喂帧 addon 与 shader）。
          
      en: >
          Installs DLSS5-Feeder (feed add-on and shader).
          
  - protocol: rpc
    path: "install_immersse"
    description:
      zh: >
          安装 iMMERSE shader 与贴图。
          
      en: >
          Installs iMMERSE shaders and textures.
          
  - protocol: rpc
    path: "install_dlssnr_variant"
    description:
      zh: >
          安装按架构重定向的运行库变体。
          
      en: >
          Installs an architecture-redirected runtime variant.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases.catalog
    label: {zh: "清单与路径", en: "Catalog"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.plan
    label: {zh: "判定", en: "Decisions"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.ports
    label: {zh: "端口", en: "Ports"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.state
    label: {zh: "在位判断", en: "Presence"}
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "常量", en: "Constants"}
---
