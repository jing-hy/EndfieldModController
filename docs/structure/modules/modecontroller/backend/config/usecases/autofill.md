---
uid: 3503fbf1
id: modecontroller.backend.config.usecases.autofill
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "留空补齐", en: "Fill-in-the-Blanks"}
description:
  zh: >
      留空 = 自动真的成立：关键路径按内嵌组件补齐（浅探测毫秒级，深探测才允许扫盘 —— 深探测曾让窗口等到 9.8 秒才可见），空串按 dataclass 默认值回填（否则会被解析成数据根本身）。Lite 版不回填 ReShade 侧字段。
      
  en: >
      Making leave-blank-actually-automatic: fill key paths from built-in components (shallow is milliseconds, deep may scan, and deep once delayed the window to 9.8s), and refill empty strings from the dataclass defaults (an empty path resolves to the data root itself). Lite never fills ReShade-side fields.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.665Z"
fingerprint: c6a6b82564487523a0e7834dc68b0ca1028098dc1939fb07010305d98ec53c31
source:
  - path: "endfieldmodcontroller/usecases/config/autofill.py"
    line: 1
    end_line: 124
apis:
  - protocol: rpc
    path: "config.usecases.autofill:autofill"
    description:
      zh: >
          按浅/深两档补齐关键路径
          
      en: >
          Fill key paths, shallow or deep
          
  - protocol: rpc
    path: "config.usecases.autofill:normalize_blank_paths"
    description:
      zh: >
          空串按默认值回填
          
      en: >
          Refill empty strings from defaults
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases.staging
    label: {zh: "铺之前对齐中转目录", en: "Aligns staging first"}
  - kind: dataflow
    to: modecontroller.backend.config.defaults
    to_api: "rpc:config_defaults:DATA_ROOT_RELATIVE_FIELDS"
    label: {zh: "用相对字段清单", en: "Uses relative fields"}
---
