---
uid: b1d12005
id: modecontroller.backend.config.model
parent: modecontroller.backend.config
tags: [config]
name: {zh: "配置模型", en: "Config Model"}
description:
  zh: >
      配置模型与路径推导：AppConfig 数据类（库/运行/中转/游戏目录路径与几十个开关）、原子写与损坏配置隔离、老配置迁移。含 2026-12-05 加的 update_channel（stable / preview，默认 stable）。
      
  en: >
      Configuration model and path derivation: the AppConfig dataclass, atomic save with corruption quarantine, old-config migration. Includes update_channel (stable / preview, default stable) added 2026-12-05.
      
revision: 12ec177fe78279cdd8c6e3c25f65e8a926c10714
updated_at: "2026-12-06T05:26:52.960Z"
fingerprint: d887bf9f3602f9688aa34a2e9c322260b7e3c7ae7ce0b352328e0868eef8e394
source:
  - path: "endfieldmodcontroller/config.py"
    line: 356
    end_line: 1344
  - path: "endfieldmodcontroller/config.py"
    line: 1405
    end_line: 1413
apis:
  - protocol: rpc
    path: "config.AppConfig"
    description:
      zh: >
          唯一的配置对象：几十个持久字段，加上其他模块都依赖的路径推导。
          
      en: >
          The one configuration object: dozens of persisted fields plus the path derivation everything else depends on.
          
  - protocol: rpc
    path: "config.autofill"
    description:
      zh: >
          用内置组件补齐空白字段 —— 默认只查内嵌/相对路径（毫秒级），需要时才深扫。
          
      en: >
          Fill blank fields from built-in components — cheap by default, deep scan on request.
          
  - protocol: rpc
    path: "config.cached_detect"
    description:
      zh: >
          读缓存的探测结果 —— **故意不触发扫描**（启动才快得起来）。
          
      en: >
          Read a cached detection result — deliberately never triggers a scan (that is what keeps startup instant).
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.data-root
    label: {zh: "调用其函数", en: "Calls its functions"}
---
