---
uid: 776ab8e3
id: modecontroller.backend.launch.signing
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "签名密钥", en: "Signing Key"}
description:
  zh: >
      XXMI 设置文件的签名密钥维护。
      
  en: >
      Keeps the XXMI settings signature key present.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.754Z"
fingerprint: 85337dfac3cab6e17718df7881660fa3b38574ab2340383087b8a48846c2734a
source:
  - path: "endfieldmodcontroller/launch/signing.py"
    line: 1
    end_line: 121
apis:
  - protocol: rpc
    path: "launch.signing.ensure_xxmi_signing_key"
    description:
      zh: >
          确保 XXMI 的签名密钥**和** `Security.user_signature` 都在；缺了就生成一对。
          
      en: >
          Public entry ensure_xxmi_signing_key of Signing Key.
          
  - protocol: rpc
    path: "launch.signing.sign_xxmi_setting"
    description:
      zh: >
          用 XXMI 自己的私钥给「危险设置」的值签名。
          
      en: >
          Public entry sign_xxmi_setting of Signing Key.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
---
