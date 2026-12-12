---
uid: d1a50102
id: modecontroller.backend.dlss5.interface.files
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "文件与安装标记", en: "Files and Markers"}
description:
  zh: >
      marker 读写（记各组件装到哪个版本）、原子写与同内容免写、旧文件备份成 .bak-毫秒戳、临时目录、暂存名。
      
  en: >
      Reads and writes the per-component version marker, atomic writes that skip identical content, millisecond-stamped backups, temp dirs and staging names.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.522Z"
fingerprint: cf98261f226fcd3004a04352274a64cc639fa0a2030f029e27a3ac2899fb560b
source:
  - path: "endfieldmodcontroller/dlss5/files.py"
    line: 1
    end_line: 102
apis:
  - protocol: rpc
    path: "read_marker"
    description:
      zh: >
          读各组件的已装版本标记。
          
      en: >
          Reads the per-component installed-version marker.
          
  - protocol: rpc
    path: "write_marker"
    description:
      zh: >
          记录某组件装到了哪个版本。
          
      en: >
          Records which version a component was installed at.
          
  - protocol: rpc
    path: "write_atomic"
    description:
      zh: >
          原子写入；内容一致就不写也不备份。
          
      en: >
          Atomic write; identical content is neither rewritten nor backed up.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "常量", en: "Constants"}
---
