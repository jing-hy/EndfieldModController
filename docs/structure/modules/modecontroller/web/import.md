---
uid: b1d13007
id: modecontroller.web.import
parent: modecontroller.web
tags: [import]
name: {zh: "拖放导入", en: "Drag & Drop Import"}
description:
  zh: >
      拖放导入（Vue）：分块上传 1 MB/块、提示层松开即消失、导入后按 need_confirm 给出归属提示。
      
  en: >
      Drag-and-drop import (Vue): 1 MB chunked upload, hint layer disappears on release, ownership hint after import.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.629Z"
fingerprint: 7a85baeda80d02ddc427b2d2ab72d6b2be0bd658c909dfdfe795b6d1053a7722
source:
  - path: "frontend/src/lib/importMod.js"
    line: 1
    end_line: 135
apis:
  - protocol: rpc
    path: "web.importDroppedFile"
    description:
      zh: >
          读拖进来的文件、分块转 base64、带进度提示交给后端导入。
          
      en: >
          Read a dropped file, base64 it in chunks, and hand it to the backend importer with a progress hint.
          
  - protocol: rpc
    path: "web.initDragImport"
    description:
      zh: >
          整页拖放导入（只在 Mod 库页生效；**一松手提示就消失**）。
          
      en: >
          Whole-page drag & drop import (only active on the library tab; hint disappears the moment you drop).
          
deps:
  - kind: call
    to: modecontroller.backend.api.archive-import
    label: {zh: "把压缩包送上去", en: "Sends archive up"}
  - kind: reference
    to: modecontroller.web.bridge
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.dialogs
    label: {zh: "导入并使用", en: "Imports and uses"}
---
