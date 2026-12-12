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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.635Z"
fingerprint: 77e7d7c7b0750df9e7e197be24989e97b0b9edfd4ecef42809a4ac66a1cfa6f4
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
