---
uid: b4000006
id: modecontroller.web.domain.dialog-types
parent: modecontroller.web.domain
tags: [frontend, types]
name: {zh: "对话框类型声明", en: "Dialog Types"}
description:
  zh: >
      dialog.js 的选项与返回值声明。
      
  en: >
      Type declarations for dialogs.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.027Z"
fingerprint: 0e13f0a8ad8250e1d3f289d3944584e0036ade0c33ba5606b427b2f0cf3d3313
source:
  - path: "frontend/src/lib/dialog.d.ts"
apis:
  - protocol: rpc
    path: "lib.dialog.d.showModalDialog"
    description:
      zh: >
          showModalDialog 的对外入口。
          
      en: >
          Public entry showModalDialog of Dialog Types.
          
  - protocol: rpc
    path: "lib.dialog.d.showAlert"
    description:
      zh: >
          showAlert 的对外入口。
          
      en: >
          Public entry showAlert of Dialog Types.
          
  - protocol: rpc
    path: "lib.dialog.d.showToast"
    description:
      zh: >
          showToast 的对外入口。
          
      en: >
          Public entry showToast of Dialog Types.
          
  - protocol: rpc
    path: "lib.dialog.d.showConfirm"
    description:
      zh: >
          showConfirm 的对外入口。
          
      en: >
          Public entry showConfirm of Dialog Types.
          
  - protocol: rpc
    path: "lib.dialog.d.showError"
    description:
      zh: >
          showError 的对外入口。
          
      en: >
          Public entry showError of Dialog Types.
          
  - protocol: rpc
    path: "lib.dialog.d.showProgressToast"
    description:
      zh: >
          showProgressToast 的对外入口。
          
      en: >
          Public entry showProgressToast of Dialog Types.
          
---
