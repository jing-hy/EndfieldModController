---
uid: b1d12005
id: modecontroller.backend.config.model
parent: modecontroller.backend.config
tags: [config, model, facade]
name: {zh: "配置模型与门面", en: "Config Model & Facade"}
description:
  zh: >
      唯一的那份配置对象：86 个持久字段（库/运行/中转/游戏目录路径与几十个开关，注释就是字段语义）、asdict 契约、脏标记、一参私有迁移兼容，加上拆包前沿用下来的全部公开入口。判断与 IO 已下沉，这里只剩委托与组合根。
      
  en: >
      The one configuration object: 86 persisted fields (library/runtime/staging/game paths plus dozens of switches, comments carrying their meaning), the asdict contract, the dirty flag, one-argument private migration compatibility, and every public entry kept from before the split. Rules and IO moved down; this file delegates and wires.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.487Z"
fingerprint: d50b641808fc8822415245f220133299d1c8f379e17e567bc2f627b8d2520f84
source:
  - path: "endfieldmodcontroller/config.py"
    line: 1
    end_line: 718
apis:
  - protocol: rpc
    path: "config:AppConfig"
    description:
      zh: >
          唯一的配置对象（字段 + 路径属性 + 契约）
          
      en: >
          The one config object (fields + path properties + contract)
          
  - protocol: rpc
    path: "config:load"
    description:
      zh: >
          读配置（顺序与判断在用例层）
          
      en: >
          Load config (order and rules live in the usecases)
          
  - protocol: rpc
    path: "config:save"
    description:
      zh: >
          保存配置（原子写 + 清脏标记）
          
      en: >
          Save config (atomic write + clear dirty flag)
          
  - protocol: rpc
    path: "config:autofill"
    description:
      zh: >
          把留空的关键路径按内嵌组件补齐
          
      en: >
          Fill blank key paths from built-in components
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases
    label: {zh: "按顺序调用例", en: "Calls usecases in order"}
  - kind: call
    to: modecontroller.backend.config.adapters
    label: {zh: "组合根注入端口", en: "Injects ports"}
  - kind: reference
    to: modecontroller.backend.config.defaults
    label: {zh: "再导出白名单", en: "Re-exports whitelists"}
  - kind: reference
    to: modecontroller.backend.config.roots
    label: {zh: "再导出根路径", en: "Re-exports roots"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "再导出探测入口", en: "Re-exports detection"}
  - kind: reference
    to: modecontroller.backend.config.files
    label: {zh: "再导出损坏隔离", en: "Re-exports quarantine"}
---
