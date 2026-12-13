---
uid: a1c0c004
id: modecontroller.backend.assets.interface.models
parent: modecontroller.backend.assets.interface
tags: [assets, models]
name: {zh: "资产数据载体", en: "Asset Models"}
description:
  zh: >
      跨层流动的纯数据：单个资产的处理结果（AssetResult）、一份运行库的选型结论（DlssnrChoice）、进度回调类型。只有 dataclass 与类型别名，没有 IO 与判断。
      
  en: >
      Pure data crossing layer boundaries: one asset's result (AssetResult), one runtime's selection verdict (DlssnrChoice), and the progress callback type. Dataclasses and aliases only; no IO, no logic.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.910Z"
fingerprint: aad567516aae72ab8d654b0786608673c2a741394415886a24d67e7abff02e07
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
