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
      
revision: 0a27aba831aafce77c143a76e949eafc36342f80
updated_at: "2026-12-05T06:48:16.643Z"
fingerprint: 29c87fe7be06c2b00c7ae77edd1740f6e6299b070c7ee15abd43280c56929362
source:
  - path: "endfieldmodcontroller/config.py"
    line: 1
    end_line: 1615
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
          
---
