---
uid: b1d0a002
id: modecontroller.backend.library.ini-parse
parent: modecontroller.backend.library
tags: [ini]
name: {zh: "ini 解析与命名空间", en: "Ini Parsing & Namespace"}
description:
  zh: >
      把 Mod 的 ini 解析成段落，并读出真正要紧的几样：namespace、[Constants] 里的全局变量、绝对变量引用，以及 3DMigoto 对段名的命名空间化写法。
      
  en: >
      Parse a mod ini into sections and read the pieces that matter: namespace, [Constants] globals, absolute variable references, and the 3DMigoto namespaced form of a section name.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.831Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 196
    end_line: 230
  - path: "endfieldmodcontroller/core.py"
    line: 233
    end_line: 240
  - path: "endfieldmodcontroller/core.py"
    line: 243
    end_line: 261
  - path: "endfieldmodcontroller/core.py"
    line: 1515
    end_line: 1528
  - path: "endfieldmodcontroller/core.py"
    line: 1832
    end_line: 1843
apis:
  - protocol: rpc
    path: "split_ini"
    description:
      zh: >
          把 ini 文本切成段。
          
      en: >
          Split ini text into sections.
          
  - protocol: rpc
    path: "parse_namespace"
    description:
      zh: >
          读出 Mod ini 里声明的 namespace。
          
      en: >
          Read the namespace declared by a mod's ini.
          
  - protocol: rpc
    path: "parse_constants"
    description:
      zh: >
          读出 Mod 在 [Constants] 里暴露的全局变量（就是它可切换的那些）。
          
      en: >
          Read the [Constants] globals a mod exposes (its switchable variables).
          
  - protocol: rpc
    path: "absolute_var"
    description:
      zh: >
          拼出带命名空间的绝对变量引用。
          
      en: >
          Build the absolute variable reference for a namespaced variable.
          
  - protocol: rpc
    path: "namespaced_section_reference"
    description:
      zh: >
          把段名改写成 3DMigoto 的命名空间写法。
          
      en: >
          Rewrite a section name into 3DMigoto's namespaced form.
          
---
