---
uid: 5b13b8f4
id: modecontroller.backend.selfcheck.iface.packages
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "随包清单", en: "Bundled Packages"}
description:
  zh: >
      可下载名与组件键映射。
      
  en: >
      可下载名与组件键映射。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.728Z"
fingerprint: 2a4f97a9d3823398f3fd1d65bc8a64dc62a7b60a8563b5b434a218b26df772a9
source:
  - path: "endfieldmodcontroller/selfcheck/packages.py"
    line: 1
    end_line: 42
apis:
  - protocol: rpc
    path: "selfcheck.packages.downloadablenames"
    description:
      zh: >
          对外接口 downloadable_names
          
      en: >
          Public entry downloadable_names
          
  - protocol: rpc
    path: "selfcheck.packages.componentkeyforfile"
    description:
      zh: >
          对外接口 component_key_for_file
          
      en: >
          Public entry component_key_for_file
          
  - protocol: rpc
    path: "selfcheck.packages.installcomponent"
    description:
      zh: >
          对外接口 install_component
          
      en: >
          Public entry install_component
          
---
