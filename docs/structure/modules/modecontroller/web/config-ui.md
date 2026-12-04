---
uid: b1d1300c
id: modecontroller.web.config-ui
parent: modecontroller.web
tags: [settings]
name: {zh: "设置表单", en: "Settings Form"}
description:
  zh: >
      设置浮窗的分区与字段：通用 / 外观 / 路径 / 下载 / Web 服务 / 维护 / 调试，每项直接写 config。维护区含「更新通道」下拉（正式版 / 预览版）与「检查程序更新」。
      
  en: >
      The settings dialog sections and fields, each writing config directly. The maintenance section holds the update-channel dropdown and the update check.
      
revision: 01c9067c44c96d7124d3def7d7a09812f0339e8c
updated_at: "2026-12-04T17:00:58.157Z"
fingerprint: 2f17e161ef27a2a88b647a5888eeb1e57eec1070e9b6bec3df97571c6954a787
source:
  - path: "frontend/src/pages/SettingsPage.vue"
    line: 1
    end_line: 1425
apis:
  - protocol: rpc
    path: "web.refreshFromState"
    description:
      zh: >
          把后端状态灌进表单，并重渲所有依赖它的地方（含只读的「主路径」）。
          
      en: >
          Pull the whole backend state into the form and re-render everything that depends on it (including the read-only main path).
          
  - protocol: rpc
    path: "web.refreshPaths"
    description:
      zh: >
          刷新设置页的路径字段与推导出来的路径标签。
          
      en: >
          Refresh the settings page path fields and the derived path labels.
          
  - protocol: rpc
    path: "web.saveConfig"
    description:
      zh: >
          保存设置 —— 特殊字段（如备份目录）走各自带校验的 API；留空的路径后端会按默认值回填。
          
      en: >
          Save settings — special fields (like the backup directory) go through their own validated API; blank paths are refilled by the backend.
          
  - protocol: rpc
    path: "web.asStoredPath"
    description:
      zh: >
          把自动探测到的路径写成“数据根内→相对 / 根外→绝对”再存。
          
      en: >
          Store an auto-detected path as relative inside the data root, absolute outside.
          
deps:
  - kind: call
    to: modecontroller.backend.api.settings
    label: {zh: "保存配置", en: "Saves config"}
---
