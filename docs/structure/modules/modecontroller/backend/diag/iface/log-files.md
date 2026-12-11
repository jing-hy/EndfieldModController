---
uid: 3239c636
id: modecontroller.backend.diag.iface.log-files
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "日志文件", en: "Log Files"}
description:
  zh: >
      会话/每日/启动日志路径、追加写、轮转与清理原语。
      
  en: >
      会话/每日/启动日志路径、追加写、轮转与清理原语。
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.318Z"
fingerprint: c13d7d6bb9cee83d15c3c024b942f53768e702571c1c6f146c8d062ed468a6e6
source:
  - path: "endfieldmodcontroller/diag/log_files.py"
    line: 1
    end_line: 79
apis:
  - protocol: rpc
    path: "append_line"
    description:
      zh: >
          对外接口 append_line
          
      en: >
          Public entry append_line
          
  - protocol: rpc
    path: "diag.log_files.write_text"
    description:
      zh: >
          对外接口 write_text
          
      en: >
          Public entry write_text
          
  - protocol: rpc
    path: "read_lines"
    description:
      zh: >
          对外接口 read_lines
          
      en: >
          Public entry read_lines
          
---
