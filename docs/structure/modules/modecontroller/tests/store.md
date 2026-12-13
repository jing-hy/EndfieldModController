---
uid: b7ef5b15
id: modecontroller.tests.store
parent: modecontroller.tests
tags: [tests]
name: {zh: "Mod 商城", en: "Mod Store"}
description:
  zh: >
      商城目录 / 搜索 / 详情、站点分类推断、GameBanana 选文件策略、商城页滚动与图片慢加载。这个域的前端行为留在这里，不搬去 frontend 组。
      
  en: >
      Store catalog / search / details, site category inference, GameBanana file selection, store-page scrolling and slow image loading. Per-domain frontend behaviour stays here.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.021Z"
fingerprint: 5e52037d3eba3686a7bdfd3bd11c20533bd2238abd6fc77b93561a5b1d71eb0c
source:
  - path: "tests/store/test_gamebanana_no_split.py"
  - path: "tests/store/test_moddl_gamebanana.py"
  - path: "tests/store/test_modstore_counts.py"
  - path: "tests/store/test_modstore.py"
  - path: "tests/store/test_site_category_inference.py"
  - path: "tests/store/test_store_detail_images.py"
  - path: "tests/store/test_store_installed.py"
  - path: "tests/store/test_store_refresh_and_lightbox.py"
  - path: "tests/store/test_store_scroll_and_speed_format.py"
apis:
  - protocol: rpc
    path: "store.test_gamebanana_no_split.test_gamebanana_subdomains_never_split"
    description:
      zh: >
          ★ 香蕉网全部子域都不许并发分块（后缀匹配 ⇒ 编号动态覆盖，不写死）。
          
      en: >
          Public entry test_gamebanana_subdomains_never_split of Mod Store.
          
  - protocol: rpc
    path: "store.test_gamebanana_no_split.test_other_hosts_still_split"
    description:
      zh: >
          别的域名（镜像线路等）照常允许分块 —— 别把整个机制关掉。
          
      en: >
          Public entry test_other_hosts_still_split of Mod Store.
          
  - protocol: rpc
    path: "store.test_gamebanana_no_split.test_explicit_always_still_wins"
    description:
      zh: >
          用户/调用方显式要求加速时仍然放行（`policy="always"`），不改变既有语义。
          
      en: >
          Public entry test_explicit_always_still_wins of Mod Store.
          
  - protocol: rpc
    path: "store.test_gamebanana_no_split.test_mod_download_preserves_user_policy"
    description:
      zh: >
          ★ Mod 下载入口不得改写用户的档位（2026-12-03 用户反馈的现场）。
          
      en: >
          Public entry test_mod_download_preserves_user_policy of Mod Store.
          
  - protocol: rpc
    path: "store.test_moddl_gamebanana.env_split_mod_files"
    description:
      zh: >
          env_split_mod_files 的对外入口。
          
      en: >
          Public entry env_split_mod_files of Mod Store.
          
  - protocol: rpc
    path: "store.test_moddl_gamebanana.test_picks_newest_not_first"
    description:
      zh: >
          ⭐ 核心回归：不能取列表第一个，要取**更新时间最新**的。
          
      en: >
          Public entry test_picks_newest_not_first of Mod Store.
          
deps:
  - kind: reference
    to: modecontroller.backend.store
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.store
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.web.store
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
