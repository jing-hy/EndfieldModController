---
uid: 79db2091
id: modecontroller.backend.deps.usecases.batch
parent: modecontroller.backend.deps.usecases
tags: [refactor-v2]
name: {zh: "批量更新", en: "Batch Update"}
description:
  zh: >
      先把所有项都跑一遍（单项失败不中断其它），再对失败项重试，最多 3 次。
      
  en: >
      Run everything once (one failure does not stop the rest), then retry the failures up to three times.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.513Z"
fingerprint: f3fd1c7e6f00d67542770f593b3f926244b95a68382348b2d5337556da4789f5
source:
  - path: "endfieldmodcontroller/usecases/deps/batch.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.batch.update_all"
    description:
      zh: >
          批量更新。
          
      en: >
          Batch update.
          
  - protocol: rpc
    path: "deps.batch.run_batch_with_retry"
    description:
      zh: >
          带重试的批处理。
          
      en: >
          Batch with retries.
          
---
