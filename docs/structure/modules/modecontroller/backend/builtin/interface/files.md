---
uid: de75f78c
id: modecontroller.backend.builtin.interface.files
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "marker 与文件原语", en: "Marker & File Primitives"}
description:
  zh: >
      marker 读写、原子写、同内容免写、用户配置快照与还原、临时目录、哈希、库冲突判据转发。
      
  en: >
      marker 读写、原子写、同内容免写、用户配置快照与还原、临时目录、哈希、库冲突判据转发。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.494Z"
fingerprint: 10054a1cfa3c590fd48966ce33cb7328539e89fd9e94b3b4d76c6a89bb6b0b98
source:
  - path: "endfieldmodcontroller/builtin/files.py"
apis:
  - protocol: rpc
    path: "builtin.files.read_marker"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.files.write_atomic"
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
