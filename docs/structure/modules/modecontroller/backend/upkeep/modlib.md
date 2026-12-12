---
uid: b1d1100c
id: modecontroller.backend.upkeep.modlib
parent: modecontroller.backend.upkeep
tags: [library, trash]
name: {zh: "Mod 移出库", en: "Mod Trash / Remove"}
description:
  zh: >
      把用户主动移出的 Mod 从库里搬到 runtime\backups\mod-trash（删除 ≠ 真删，可手动找回）。2026-11-27 起不再包含任何「修复损坏 Mod / 回滚」逻辑。
      
  en: >
      Moves user-removed mods from the library into runtime\backups\mod-trash (never a real delete, recoverable by hand). Since 2026-11-27 it no longer contains any mod-repair or rollback logic.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.586Z"
fingerprint: 91c96aa4a69f905b10f80562420434e819001d0a83fd2d9a0722e197d5c9716c
source:
  - path: "endfieldmodcontroller/modlib.py"
    line: 43
    end_line: 56
apis:
  - protocol: rpc
    path: "modlib.delete_mod"
    description:
      zh: >
          把一个 Mod 目录整份移到回收区（runtime\backups\mod-trash/<时间戳>/），保留全部文件。
          
      en: >
          Moves a whole mod directory into the trash folder, keeping every file.
          
---
