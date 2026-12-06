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
      
revision: 2cf0e1e58c0b475ee84e918df1f6ad954347c9b7
updated_at: "2026-12-06T11:22:02.475Z"
fingerprint: b53b4e93408328443a621aa5f92f0bdb4430b6a34752f9ecdfae3cc30e22aa9a
source:
  - path: "tests/store/test_gamebanana_no_split.py"
  - path: "tests/store/test_moddl_gamebanana.py"
  - path: "tests/store/test_modstore.py"
  - path: "tests/store/test_modstore_counts.py"
  - path: "tests/store/test_site_category_inference.py"
  - path: "tests/store/test_store_detail_image_slow_load.py"
  - path: "tests/store/test_store_detail_images.py"
  - path: "tests/store/test_store_refresh_and_lightbox.py"
  - path: "tests/store/test_store_scroll_and_speed_format.py"
  - path: "tests/store/test_store_scroll_restore.py"
apis: []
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
