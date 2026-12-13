---
uid: 4270675d
id: modecontroller.backend.config.paths
parent: modecontroller.backend.config
tags: [config, paths]
name: {zh: "纯路径推导", en: "Pure Path Derivation"}
description:
  zh: >
      零 IO 的路径规则：解析相对/绝对、是否落在根内、把旧数据根的绝对路径拆成（相对尾部, 疑似根）、写配置前的相对化（根内存相对、根外原样）。判据只有这一份，十几个路径属性都转调这里。
      
  en: >
      Path rules without IO: resolve relative vs absolute, is-it-inside-the-root, split an old data-root absolute path into (tail, suspected root), and normalise before storing (relative inside the root, untouched outside). One copy of each rule; the path properties delegate here.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.923Z"
fingerprint: 0f501ad5ed5e38bbbb88a41b5cd96299feac95ec29848ce48c6a7440005ed8d5
source:
  - path: "endfieldmodcontroller/config_paths.py"
    line: 1
    end_line: 96
apis:
  - protocol: rpc
    path: "config_paths:data_root_split"
    description:
      zh: >
          拆出数据根尾部与疑似根（取最左标志段）
          
      en: >
          Split tail and suspected root (leftmost)
          
  - protocol: rpc
    path: "config_paths:store_relative"
    description:
      zh: >
          写配置前归一化：根内相对、根外绝对
          
      en: >
          Normalise: relative inside, absolute outside
          
  - protocol: rpc
    path: "config_paths:within"
    description:
      zh: >
          是否落在某个根内
          
      en: >
          Whether a path lives inside a root
          
deps:
  - kind: dataflow
    to: modecontroller.backend.config.defaults
    to_api: "rpc:config_defaults:DATA_ROOT_RELATIVE_FIELDS"
    label: {zh: "用标志段判布局", en: "Uses layout markers"}
---
