---
uid: b1d1100b
id: modecontroller.backend.upkeep.self-update
parent: modecontroller.backend.upkeep
tags: [update]
name: {zh: "程序自更新", en: "Program Self-Update"}
description:
  zh: >
      程序自更新：查 GitHub release → 下载 → 退出后用 VBS 换 exe 并重启（失败回滚）。按设置里的「更新通道」取包：正式版走 releases/latest（永不拿测试包），预览版走 release 列表里最新的预发布（beta），没有预发布时回退正式版；检查缓存按通道区分。
      
  en: >
      Self-update: check the release, download, and swap the exe via a VBS script after exit (rollback on failure). The update channel decides the source: stable follows releases/latest and never sees test builds; preview takes the newest pre-release (beta) and falls back to stable.
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.973Z"
fingerprint: 3bd0958b833c06dbe5c50e844d34b4fc19c469dc61a3d70465891f01440256c5
source:
  - path: "endfieldmodcontroller/selfupdate.py"
    line: 177
    end_line: 303
  - path: "endfieldmodcontroller/selfupdate.py"
    line: 322
    end_line: 390
  - path: "endfieldmodcontroller/selfupdate.py"
    line: 582
    end_line: 686
  - path: "endfieldmodcontroller/selfupdate.py"
    line: 765
    end_line: 796
apis:
  - protocol: rpc
    path: "selfupdate.check_update"
    description:
      zh: >
          去 Release 查程序自己有没有新版。
          
      en: >
          Check the release for a newer version of the program itself.
          
  - protocol: rpc
    path: "selfupdate.download_update"
    description:
      zh: >
          下载新 exe，校验摘要（没有摘要时校验 PE 头）。
          
      en: >
          Download the new exe, verifying digest (and PE header when there is no digest).
          
  - protocol: rpc
    path: "selfupdate.apply_update"
    description:
      zh: >
          靠纯 ASCII 的 VBS 辅助脚本替换正在跑的 exe —— 脚本必须**活得比新实例久**（PyInstaller onefile 的父进程校验）。
          
      en: >
          Replace the running exe via a pure-ASCII VBS helper that must outlive the new instance (PyInstaller onefile parent check).
          
  - protocol: rpc
    path: "selfupdate.pending_payload"
    description:
      zh: >
          有没有已下载还在等的更新，它是否仍比我们新。
          
      en: >
          Is there a downloaded update still waiting, and is it still newer than us.
          
deps:
  - kind: call
    to: modecontroller.backend.components.github
    label: {zh: "用 GitHub 访问", en: "Uses GitHub access"}
  - kind: reference
    to: modecontroller.backend.config.version
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.fastnet
    label: {zh: "调用其函数", en: "Calls its functions"}
---
