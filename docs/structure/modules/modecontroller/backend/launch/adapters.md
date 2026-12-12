---
uid: c5e9037b
id: modecontroller.backend.launch.adapters
parent: modecontroller.backend.launch
tags: [launch, adapters]
name: {zh: "启动端口实现（接口）", en: "Launch Port Adapters (Interface)"}
description:
  zh: >
      把 ports 声明的每个方法薄转发到既有实现：进程/拉起走 launch.procs、spawn、state，文件侧走 activation 与 launch.reshade_runtime，第三方走 importers、integrity、runtime_deps、game_original、pso_cache、game_clean、efmi_jiggle。零判断。
      
  en: >
      Thin forwarders implementing every declared port method onto existing modules; no business decisions.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.536Z"
fingerprint: 778b42b4d3370ff414f7ae9c201435983fb7f6306f7987cb5e3552577da177d8
source:
  - path: "endfieldmodcontroller/adapters/launch_ports.py"
    line: 1
    end_line: 217
apis:
  - protocol: rpc
    path: "launch.adapters.LaunchPorts"
    description:
      zh: >
          LaunchPorts
          
      en: >
          LaunchPorts
          
deps:
  - kind: call
    to: modecontroller.backend.launch.procs
    label: {zh: "进程查询与收掉", en: "Process queries and kills"}
  - kind: call
    to: modecontroller.backend.launch.spawn
    label: {zh: "拉起子进程", en: "Spawns processes"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "日志与阶段文案", en: "Logs and stage text"}
  - kind: call
    to: modecontroller.backend.launch.reshade-runtime
    label: {zh: "ReShade 底座与 ini 同步", en: "ReShade base and ini sync"}
  - kind: call
    to: modecontroller.backend.launch.importers
    label: {zh: "注入库总装", en: "Injection library assembly"}
  - kind: call
    to: modecontroller.backend.launch.addons
    label: {zh: "插件归位与面板", en: "Add-on placement and panel"}
  - kind: call
    to: modecontroller.backend.launch.xxmi-config
    label: {zh: "XXMI 配置补写", en: "XXMI config fixes"}
  - kind: call
    to: modecontroller.backend.launch.efmi-layout
    label: {zh: "EFMI 布局判据", en: "EFMI layout checks"}
  - kind: call
    to: modecontroller.backend.launch.efmi-globals
    label: {zh: "EFMI 初始化阶段加载纠正", en: "EFMI early-include fix"}
  - kind: call
    to: modecontroller.backend.activation
    label: {zh: "staging 与手动 Mod 收编", en: "Staging and mod adoption"}
  - kind: call
    to: modecontroller.backend.selfcheck.integrity
    label: {zh: "完整性检查与修复", en: "Integrity check and repair"}
  - kind: call
    to: modecontroller.backend.builtin.facade
    label: {zh: "内置组件自愈", en: "Built-in component healing"}
  - kind: call
    to: modecontroller.backend.deps.facade
    label: {zh: "依赖补齐", en: "Dependency install"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "启动日志与快照", en: "Launch log and snapshots"}
  - kind: call
    to: modecontroller.backend.baseline.facade
    label: {zh: "原版基线核对", en: "Baseline preflight"}
  - kind: call
    to: modecontroller.backend.game.pso-cache
    label: {zh: "着色器缓存清理", en: "Shader cache cleanup"}
  - kind: call
    to: modecontroller.backend.game.clean.facade
    label: {zh: "启动前净化与快照", en: "Pre-launch purge and snapshot"}
  - kind: call
    to: modecontroller.backend.library.facade
    label: {zh: "触摸形变 Mod 入库", en: "Jiggle mod into library"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "面板部署", en: "Panel deployment"}
  - kind: reference
    to: modecontroller.backend.config.edition
    label: {zh: "版本形态", en: "Edition"}
  - kind: call
    to: modecontroller.backend.library.usecases.scan
    label: {zh: "扫库与依赖收集", en: "Library scan"}
  - kind: call
    to: modecontroller.backend.library.usecases.launchcmd
    label: {zh: "拼 XXMI 命令行", en: "Builds XXMI argv"}
---

薄包装层：每个方法只做转发与形状适配，任何「要不要做」的判断都在用例层。
