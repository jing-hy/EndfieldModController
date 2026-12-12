---
uid: 4d5a78b9
id: modecontroller.backend.library.archive-check
parent: modecontroller.backend.library
name: {zh: "压缩包完整性预检", en: "Archive Integrity Precheck"}
description:
  zh: >
      解压前先认坏包：读 zip 的 CRC-32，把「格式不支持 / 传输损坏 / 加密 / 空包」说成人话，避免解到一半才炸堆栈。
      
  en: >
      Recognises bad archives before extraction by checking zip CRC-32 and naming the real cause instead of failing mid-extract with a raw stack trace.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.525Z"
fingerprint: a8f17ee870d6cf8e7e55352bc1389fb1c2523f0d20af3174f0202e5c7e4ae776
source:
  - path: "endfieldmodcontroller/archive_check.py"
    line: 1
    end_line: 76
apis:
  - protocol: rpc
    path: "verify_archive"
    description:
      zh: >
          解压前校验一个压缩包
          
      en: >
          Verify an archive before extraction
          
---
