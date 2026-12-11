---
uid: 9ad33c7a
id: modecontroller.backend.library.character-avatars
parent: modecontroller.backend.library
name: {zh: "角色头像缓存", en: "Character Avatar Cache"}
description:
  zh: >
      首次进角色墙时从官网按需抓角色图标，存到 runtime/cache/characters 供离线显示；直链里的构建 hash 不写死，文件名来自外部页面所以先做白名单校验。
      
  en: >
      Fetches official character icons on demand into runtime/cache/characters for offline display; build hashes are not hard-coded and external filenames are validated before use.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.505Z"
fingerprint: ae6f1b8d32198a34735f1cc4552932b4c2b56bb58b48595591bd5816f54cf2fb
source:
  - path: "endfieldmodcontroller/character_avatars.py"
    line: 1
    end_line: 200
apis:
  - protocol: rpc
    path: "ensure_avatars"
    description:
      zh: >
          确保头像已缓存
          
      en: >
          Ensure avatars are cached
          
  - protocol: rpc
    path: "download_avatars"
    description:
      zh: >
          批量下载头像
          
      en: >
          Download avatars in bulk
          
  - protocol: rpc
    path: "local_avatar"
    description:
      zh: >
          已缓存头像的本地路径
          
      en: >
          Local path of a cached avatar
          
  - protocol: rpc
    path: "missing_avatars"
    description:
      zh: >
          还没缓存的头像
          
      en: >
          Avatars not cached yet
          
  - protocol: rpc
    path: "avatar_path"
    description:
      zh: >
          头像文件的缓存位置
          
      en: >
          Cache path for an avatar
          
deps:
  - kind: call
    to: modecontroller.backend.store.facade
    label: {zh: "复用图片连接与并发闸门", en: "Shares image gate"}
---
