---
uid: b1d0c008
id: modecontroller.backend.api.update
parent: modecontroller.backend.api
tags: [api, update]
name: {zh: "程序自更新", en: "App Self-Update"}
description:
  zh: >
      程序自更新：有没有待更新的版本、查 GitHub、下载新 exe，然后写一个辅助脚本并重启来完成替换（全程序最容易出问题的一段）。
      
  en: >
      Self-update from the UI: is there a pending update, check GitHub, download the new exe, then apply it by writing a helper script and restarting (the trickiest part of the whole program).
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.871Z"
fingerprint: ded49869cb051ac40881861ea7b7173b562ae98df9394e67465f541a4a83b883
source:
  - path: "endfieldmodcontroller/api.py"
    line: 1815
    end_line: 1820
  - path: "endfieldmodcontroller/api.py"
    line: 6746
    end_line: 6768
  - path: "endfieldmodcontroller/api.py"
    line: 6770
    end_line: 6773
  - path: "endfieldmodcontroller/api.py"
    line: 6775
    end_line: 6783
  - path: "endfieldmodcontroller/api.py"
    line: 6819
    end_line: 6931
apis:
  - protocol: rpc
    path: "check_app_update"
    description:
      zh: >
          去 GitHub 查程序自己有没有新版。
          
      en: >
          Check GitHub for a newer release of the program itself.
          
  - protocol: rpc
    path: "start_app_update"
    description:
      zh: >
          在界面上跑完整一轮自更新：检查 → 下载 → 等用户决定何时安装。 已有别的下载任务在跑时**明确拒绝**（`busy`），不再把那个任务的进度当自更新结果。
          
      en: >
          Runs one self-update round from the UI: check, download, then wait for the user to install. Refuses with `busy` while another download runs.
          
  - protocol: rpc
    path: "download_app_update"
    description:
      zh: >
          下载新 exe（进度按依赖任务的同一套机制上报）。
          
      en: >
          Download the new exe (with progress reported as a dependency task).
          
  - protocol: rpc
    path: "apply_app_update"
    description:
      zh: >
          替换正在跑的 exe 并靠辅助脚本重启。
          
      en: >
          Replace the running exe and restart via the helper script.
          
  - protocol: rpc
    path: "pending_update"
    description:
      zh: >
          有没有已下载、等着安装的更新（下次启动会再问一次）。
          
      en: >
          Is there a downloaded update waiting to be applied (asked again next boot).
          
deps:
  - kind: call
    to: modecontroller.backend.upkeep
    label: {zh: "调自更新实现", en: "Uses updater"}
  - kind: call
    to: modecontroller.backend.upkeep.self-update
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.api.deps
    label: {zh: "调用其函数", en: "Calls its functions"}
---
