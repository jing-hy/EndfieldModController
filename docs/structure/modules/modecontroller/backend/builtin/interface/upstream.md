---
uid: 3f804d1f
id: modecontroller.backend.builtin.interface.upstream
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "上游清单查询", en: "Upstream Queries"}
description:
  zh: >
      release / 资产 / 下载地址 / digest；Streamline 只认 x64 那份。
      
  en: >
      release / 资产 / 下载地址 / digest；Streamline 只认 x64 那份。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.495Z"
fingerprint: 7bbcde6fe3756fc8c069cedf75cb758728a79725036c50c3b2c3bb64283f86d5
source:
  - path: "endfieldmodcontroller/builtin/upstream.py"
apis:
  - protocol: rpc
    path: "builtin.upstream.latest_release_asset"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.interface.constants
    label: {zh: "调用", en: "Calls"}
---
