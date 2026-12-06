---
uid: b1d0a008
id: modecontroller.backend.library.hotkey
parent: modecontroller.backend.library
tags: [hotkey]
name: {zh: "热键接管与还原（已停用）", en: "Hotkey Takeover (disabled)"}
description:
  zh: >
      接管 Mod 自带热键的实现：在中转副本上把 `[Key*]` 改写成无害键，留备份与补丁记录以便逐字节回滚。⚠️ 2026-10-02 起**动作被 `core.HOTKEY_LOCK_ENABLED = False` 停用**（面板改成直接发 Mod 原键，锁键会让面板失效）—— 判据、代码、备份/回滚链路全都保留，改回 `True` 即复活（`tests/test_activation.py` 有复活用例）。
      
  en: >
      Implementation of hotkey takeover: rewrite `[Key*]` bindings to a harmless key on a staged copy, keeping a backup and patch record for byte-for-byte rollback. NOTE — since 2026-10-02 the **action is disabled** via `core.HOTKEY_LOCK_ENABLED = False` (the panel now sends the mod's own original keys, and locking them would break the panel); the criteria, code and backup/rollback chain are all kept and flipping the flag back to `True` revives it.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.240Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2013
    end_line: 2078
  - path: "endfieldmodcontroller/core.py"
    line: 2081
    end_line: 2085
apis:
  - protocol: rpc
    path: "patch_mod_hotkeys"
    description:
      zh: >
          接管中转副本自带的热键，并留下补丁记录以便回滚。
          
      en: >
          Take over a staged mod's own hotkeys, keeping a patch record for rollback.
          
  - protocol: rpc
    path: "restore_mod_hotkeys"
    description:
      zh: >
          把中转副本上的热键还原成原来的。
          
      en: >
          Put the original hotkeys back on a staged copy.
          
deps:
  - kind: call
    to: modecontroller.backend.library.ini-parse
    label: {zh: "改写中转的 ini", en: "Writes the staged ini"}
  - kind: call
    to: modecontroller.backend.library.util
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "调用其函数", en: "Calls its functions"}
---
