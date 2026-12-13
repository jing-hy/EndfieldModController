---
uid: f33803c8
id: modecontroller.backend.reshade.usecases.deploy
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "集成文件安装与卸载", en: "Integration Install & Remove"}
description:
  zh: >
      按清单安装集成文件并按清单精确撤回：备份名带内容指纹，失败时保留清单，清单丢了不把自有文件当原件。
      
  en: >
      Installs integration files from a manifest and removes exactly those: backups carry a content hash, the manifest survives failures, our files are never taken for originals.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.969Z"
fingerprint: 1131da9c221ffee7a05e5d9457726a57ae39c0d7713f825df4f093936a68c26b
source:
  - path: "endfieldmodcontroller/usecases/reshade/deploy.py"
    line: 1
    end_line: 251
apis:
  - protocol: rpc
    path: "reshade_integration.deploy_existing_reshade"
    description:
      zh: >
          按清单安装集成文件，卸载才能精确。
          
      en: >
          Install the integration files from a manifest so removal is exact.
          
  - protocol: rpc
    path: "reshade_integration.remove_existing_reshade"
    description:
      zh: >
          只删我们装的那些，用户自己的原样不动。
          
      en: >
          Remove exactly the files we installed, leaving the user's own alone.
          
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.detect
    label: {zh: "先探测", en: "Detects first"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.panel
    label: {zh: "取 addon 位置", en: "Gets the add-on path"}
  - kind: reference
    to: modecontroller.backend.reshade.usecases.paths
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
