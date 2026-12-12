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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.986Z"
fingerprint: ff7c7d17c0211a9ab398d5f8c297d8bef30721e954095c6407347da58b0598b3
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
