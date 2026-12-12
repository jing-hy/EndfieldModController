---
uid: c7a1d001
id: modecontroller.backend.game.clean.facade
parent: modecontroller.backend.game.clean
tags: [clean]
name: {zh: "净化门面与组合根", en: "Facade & Composition Root"}
description:
  zh: >
      30 多个调用点与 12 个测试文件按名字取用的旧入口：全部常量与函数名原样导出，真正的实现在两个子包里；唯一注入端口的地方，也是 _game_running / audit / backup_and_clean / list_backups 的打桩点。
      
  en: >
      The legacy entry 30+ call sites and 12 test files use by name: every constant and function is re-exported unchanged; the real work is in the two sub-packages. The only place that injects ports, and the patch points for _game_running / audit / backup_and_clean / list_backups.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.531Z"
fingerprint: 6081a3bb066f135e45d5a7a4e6f8439d80f9fa1b8dcb90f81cb87840baffd7e9
source:
  - path: "endfieldmodcontroller/game_clean.py"
    line: 1
    end_line: 236
apis: []
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.scan
    label: {zh: "审计入口", en: "Runs the audit"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.clean
    label: {zh: "净化入口", en: "Runs the purge"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.backups
    label: {zh: "列备份", en: "Lists backups"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.restore
    label: {zh: "还原与通用备份", en: "Restore & generic backup"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.prelaunch
    label: {zh: "启动前净化", en: "Pre-launch purge"}
  - kind: call
    to: modecontroller.backend.game.clean.adapter
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: reference
    to: modecontroller.backend.game.clean.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.facade
    label: {zh: "打桩点（游戏目录探测）", en: "Patch target (game dir)"}
---
