---
uid: a1c0c004
id: modecontroller.backend.components.assets-runtime.interface.models
parent: modecontroller.backend.components.assets-runtime.interface
tags: [assets, models]
name: {zh: "资产数据载体", en: "Asset Models"}
description:
  zh: >
      跨层流动的纯数据：单个资产的处理结果（AssetResult）、一份运行库的选型结论（DlssnrChoice）、进度回调类型。只有 dataclass 与类型别名，没有 IO 与判断。
      
  en: >
      Pure data crossing layer boundaries: one asset's result (AssetResult), one runtime's selection verdict (DlssnrChoice), and the progress callback type. Dataclasses and aliases only; no IO, no logic.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.477Z"
fingerprint: 1a5a4b39fa3c31d40045b713a63fd81a5b5d5f734bdb8f161b2e46d447bf9c25
source:
  - path: "endfieldmodcontroller/assets/models.py"
    line: 1
    end_line: 49
apis:
  - protocol: rpc
    path: "components.models.AssetResult"
    description:
      zh: >
          AssetResult
          
      en: >
          AssetResult
          
---
