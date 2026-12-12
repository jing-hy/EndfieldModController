---
uid: 1a656230
id: modecontroller.backend.shell.interface.desktop
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "桌面搬迁", en: "Desktop Relocation"}
description:
  zh: >
      桌面启动时把数据根搬到 D 盘（回退 C 盘）并在那里重启；被搬过来的实例收掉桌面那份旧 exe。
      
  en: >
      桌面启动时把数据根搬到 D 盘（回退 C 盘）并在那里重启；被搬过来的实例收掉桌面那份旧 exe。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.840Z"
fingerprint: 3c9919f6c42844be3d4068f8829067032c3fbb3e8b00c47dc0e49bac8d0f9f19
source:
  - path: "endfieldmodcontroller/shell/desktop.py"
apis:
  - protocol: rpc
    path: "shell.desktop.relocate_if_needed"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
