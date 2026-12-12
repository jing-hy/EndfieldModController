---
uid: b1d12009
id: modecontroller.backend.shell.facade
parent: modecontroller.backend.shell
tags: [entry]
name: {zh: "主入口", en: "Main Entry"}
description:
  zh: >
      对外唯一面：只做组合根（注入 14 组端口）与旧名兼容（测试与脚本按 app.xxx 打桩/取用的那些原名，逐一转发到接口层同一对象）。启动、退出、锁的真实顺序都在用例层。
      
  en: >
      The only public face: composition root (injects the 14 port groups) plus compatibility aliases for the old names tests and scripts patch or read as app.xxx, each forwarding to the same interface-layer object. The real startup, shutdown and lock ordering lives in the use cases.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.693Z"
fingerprint: ddf76610029118229f9a2e6dcff22783f5f9a0374135b07dcb3a49105f6d3253
source:
  - path: "endfieldmodcontroller/app.py"
    line: 1
    end_line: 128
apis:
  - protocol: rpc
    path: "app.main"
    description:
      zh: >
          进程入口：单实例互斥、后端就绪前先用静态加载页把窗口显示出来、绑定 js_api、起循环。
          
      en: >
          Process entry: single-instance guard, splash window before the backend is ready, bind js_api, run the loop.
          
  - protocol: rpc
    path: "app._cleanup_stale_mei_dirs"
    description:
      zh: >
          清掉残留的 `_MEI` 解压目录（否则会在 temp 里永久堆积）。
          
      en: >
          Clean stale _MEI extraction folders (otherwise they pile up in temp forever).
          
  - protocol: rpc
    path: "app._already_running"
    description:
      zh: >
          是否已有实例在跑：锁里 PID 活着 + 进程指纹匹配（或屏幕上有我们的窗口）；PID 被复用则接管锁。
          
      en: >
          Is another instance running: the locked PID is alive plus its fingerprint matches (or one of our windows exists); a recycled PID means take the lock over.
          
  - protocol: rpc
    path: "app._focus_our_window"
    description:
      zh: >
          双击图标时把已开着的窗口拉到最前面（否则用户看到的就是“没反应”）。
          
      en: >
          Bring the already-open window to the front when the icon is double-clicked.
          
deps:
  - kind: call
    to: modecontroller.backend.api.state
    label: {zh: "构造 API", en: "Builds the API"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.overlay.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.shell.ui-automation
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.observe.startup-trace
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.observe.desktop-root
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.api.launch
    label: {zh: "调用其函数", en: "Calls its functions"}
---
