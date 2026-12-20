---
uid: 3f7c1a9e
id: modecontroller.backend.launch.bootstrap
parent: modecontroller.backend.launch
tags: [launch, usecases]
name: {zh: "启动编排（用例）", en: "Launch Orchestration (Use Case)"}
description:
  zh: >
      一键启动的唯一顺序：检查 → 净化 → 铺注入 → 拉起 XXMI → 起监视；另含可单测的纯判断（环境变量、缺内置组件要不要拦、缺系统模块怎么报、提权文案）。只经端口做事，不碰 OS。
      
  en: >
      The single launch sequence plus testable pure decisions; reaches the outside only through declared ports.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 3f024e24f4fa23123379f9d7a0a6ba70027b041084b001d94ab2cc06b965c2bd
source:
  - path: "endfieldmodcontroller/usecases/bootstrap.py"
    line: 1
    end_line: 662
apis:
  - protocol: rpc
    path: "usecases.bootstrap.launch_env_from"
    description:
      zh: >
          纯函数：在给定的环境快照上算出启动要用的环境变量（**不读 `os.environ`**）。
          
      en: >
          Public entry launch_env_from of Launch Orchestration (Use Case).
          
  - protocol: rpc
    path: "usecases.bootstrap.missing_modules_block"
    description:
      zh: >
          净化后缺系统模块 ⇒ 返回「停止启动 + 交给下载页补回」的结果（**不是异常**）。
          
      en: >
          Public entry missing_modules_block of Launch Orchestration (Use Case).
          
  - protocol: rpc
    path: "usecases.bootstrap.blocking_builtin_components"
    description:
      zh: >
          哪些内置组件"本地没有、要联网补" ⇒ 启动必须停下（交给下载页）。
          
      en: >
          Public entry blocking_builtin_components of Launch Orchestration (Use Case).
          
  - protocol: rpc
    path: "usecases.bootstrap.elevated_start_hint"
    description:
      zh: >
          告诉用户「怎么用管理员身份重开本程序」。
          
      en: >
          Public entry elevated_start_hint of Launch Orchestration (Use Case).
          
  - protocol: rpc
    path: "usecases.bootstrap.reshade_notice"
    description:
      zh: >
          游戏目录里还残留 ReShade 时的提示语（原样两个版本，Lite 与完整版分开说）。
          
      en: >
          Public entry reshade_notice of Launch Orchestration (Use Case).
          
  - protocol: rpc
    path: "usecases.bootstrap.build_launch_env"
    description:
      zh: >
          壳：把当前环境快照交给纯函数 `launch_env_from`。
          
      en: >
          Public entry build_launch_env of Launch Orchestration (Use Case).
          
deps:
  - kind: call
    to: modecontroller.backend.launch.ports
    label: {zh: "经端口调接口层", en: "Calls ports"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "读配置模型", en: "Reads the config model"}
---

启动编排本体。

顺序只写这一个文件；`launch/sequence.py` 只是把端口注入进来的组合根。
