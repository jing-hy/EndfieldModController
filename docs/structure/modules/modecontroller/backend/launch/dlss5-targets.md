---
uid: b1d0d004
id: modecontroller.backend.launch.dlss5-targets
parent: modecontroller.backend.launch
tags: [dlss5]
name: {zh: "XXMI 注入库", en: "XXMI Injection Library"}
description:
  zh: >
      注入库（extra_libraries）里到底写什么、以及它必须和谁一致：ReShade 底座 d3d12.dll + EFMI 的 d3d11.dll（顺序不能反）。列的那份 loader 必须与 XXMI 自己会注入的那份是同一个文件（同路径它才会去重）—— importer_folder 被指到别处（实测是 Mod 库）时 XXMI 会去注入另一份同名 loader，此时不再叠加第二条，并把那个配置字段自动改回这个 XXMI 自己的目录（原值备份、可回滚）。
      
  en: >
      What goes into the injection library (extra_libraries) and who it must agree with: the ReShade base d3d12.dll plus EFMI's d3d11.dll, in that order. The loader listed must be the same file XXMI itself injects (same path, so it dedupes); when importer_folder points elsewhere XXMI injects a second same-named loader, so no second entry is added and that setting is repaired back to this installation's own directory.
      
revision: 5ab3199b627be2911ff87c6a821aa7fe5c883fd6
updated_at: "2026-12-06T02:38:45.840Z"
fingerprint: 9d824279c17e964fbb529b56abe133ee75866b9c274a5a39b5d10da5c364bc76
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 809
    end_line: 1038
  - path: "endfieldmodcontroller/launcher.py"
    line: 1620
    end_line: 1676
  - path: "endfieldmodcontroller/launcher.py"
    line: 1703
    end_line: 1724
  - path: "endfieldmodcontroller/launcher.py"
    line: 1727
    end_line: 1827
  - path: "endfieldmodcontroller/launcher.py"
    line: 1949
    end_line: 2037
  - path: "endfieldmodcontroller/launcher.py"
    line: 2074
    end_line: 2147
apis:
  - protocol: rpc
    path: "dlss5_injection_targets"
    description:
      zh: >
          这次部署里注入库该列哪些 dll：ReShade 底座 + EFMI loader（后者与 XXMI 自己那份同路径时才列）。
          
      en: >
          Which DLLs the injection library should list: the ReShade base plus the EFMI loader (listed only when it is the same file XXMI itself injects).
          
  - protocol: rpc
    path: "configure_dlss5_injection"
    description:
      zh: >
          一步配好注入库及其签名（先纠正 XXMI 的 EFMI 运行目录、再重新读配置写入）。
          
      en: >
          Configure the injection library and its signing in one step (repair XXMI's EFMI folder first, then re-read the config before writing).
          
  - protocol: rpc
    path: "ensure_efmi_importer_folder"
    description:
      zh: >
          把 XXMI 的 EFMI 运行目录改回这个 XXMI 自己的那份（原值备份、可回滚）—— 避免它去注入另一个目录里的同名 loader。
          
      en: >
          Repair XXMI's EFMI importer folder back to this installation's own directory (backed up, reversible) so it stops injecting a same-named loader from elsewhere.
          
  - protocol: rpc
    path: "xxmi_importer_folder"
    description:
      zh: >
          读出 XXMI 的 importer_folder 现状：原值、解析路径、是否在这个 XXMI 树内、里面有没有 d3d11.dll / d3dx.ini。
          
      en: >
          Read the current importer_folder: raw value, resolved path, whether it is inside this XXMI, and whether d3d11.dll / d3dx.ini live there.
          
  - protocol: rpc
    path: "xxmi_foreign_loader"
    description:
      zh: >
          判断 XXMI 自己会不会去注入一份落在这个 XXMI 之外的 loader。
          
      en: >
          Detect whether XXMI would inject a loader living outside this installation.
          
  - protocol: rpc
    path: "prepare_reshade_runtime"
    description:
      zh: >
          把 ReShade 运行时、环境变量与 shader 搜索路径摆好。
          
      en: >
          Stage the ReShade runtime with the right environment and effect search paths.
          
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.panel
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.xxmi-signing
    label: {zh: "调用其函数", en: "Calls its functions"}
---
