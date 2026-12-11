---
uid: b1d11004
id: modecontroller.backend.builtin.facade
parent: modecontroller.backend.builtin
tags: [builtin]
name: {zh: "内置组件", en: "Built-in Components"}
description:
  zh: >
      对外唯一面：组件常量与判据原样 re-export，14 个编排入口（四个安装器 / Streamline 下载与落位 / ensure_all / 报告 / 预演 / VC++ 结论 / 目标根 / marker）都注入端口后转调用例层。
      
  en: >
      The only public face: re-exports the component constants and predicates, and forwards the 14 orchestration entries (four installers, Streamline fetch and deploy, ensure_all, report, dry run, VC++ verdict, target roots, marker) into the use cases with ports injected.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.319Z"
fingerprint: 8fd4a3401b183f59daba909664923d9ae95f76424395a662c88d677bbdff418c
source:
  - path: "endfieldmodcontroller/runtime_deps.py"
    line: 1
    end_line: 188
apis:
  - protocol: rpc
    path: "runtime_deps.ensure_all"
    description:
      zh: >
          维护 XXMI / 库集 / EFMI / Poser 的唯一枢纽 —— 往这里加一项就同时进入全部四条链路。
          
      en: >
          The single hub that keeps XXMI / libs / EFMI / Poser in place — adding a component here wires it into all four routes at once.
          
  - protocol: rpc
    path: "runtime_deps.builtin_report"
    description:
      zh: >
          逐组件的内置报告，合并进依赖页显示。
          
      en: >
          Per-component built-in report merged into the dependency page.
          
---
