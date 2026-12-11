// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页 / 辅助页这一轮**新增**的英文词条（2026-12-11 前端第二基准轮 · lane deps）。
// 独立成文件：i18n.js 用 import.meta.glob 合并 en/*.js，加词条不用改别人的片段（也不改 pages.js）。
export default {
  // ---- 依赖页：卡内加载 / 空 / 出错三态 --------------------------------------
  "正在读取组件状态…": "Reading component status…",
  "读完后列表会自动出现（首次启动要扫一遍库）。":
    "The list appears as soon as the status is in (the first launch has to scan the library).",
  "读取组件状态失败": "Couldn't read the component status",
  "读取失败": "Read failed",
  "没有读到组件清单（后端没有回应）。点「重试」再读一次。":
    "The component list didn't load (the backend didn't answer). Click Retry to read it again.",
  "没有需要检查的组件": "Nothing to check",
  "点「重新扫描」重读一次；组件清单来自程序的依赖报告。":
    "Click Rescan to read it again; the list comes from the app's dependency report.",

  // ---- 依赖页：卡头角标与阶段文字 -------------------------------------------
  "正在读取…": "Reading…",
  "个组件": "components",

  // ---- 依赖页：dry-run 弹窗的一句下一步 -------------------------------------
  "要装/要更新的话，点上面的「下载并补齐组件」（进度在「下载」页看）。":
    "To install or update, use Download and complete components above (progress shows on the Downloads page).",

  // ---- 依赖页：任务结束的 toast --------------------------------------------
  " 项失败 —— 详情见「下载」页的安装日志":
    " item(s) failed — see the install log on the Downloads page",
  " 项缺失 —— 详情见「下载」页的安装日志":
    " item(s) still missing — see the install log on the Downloads page",

  // ---- Mod 下载提醒（依赖页守着的边沿提示）--------------------------------
  "· 去「下载」页点「继续」，它会从断点接着下，已下完的部分不用重来":
    "· Go to the Downloads page and click Resume — it continues from the breakpoint, finished parts are kept",
  "（没有更多信息，详见「下载」页的日志）":
    "(No further details — see the log on the Downloads page)",
  "去「下载」页点「继续」会从断点接着下，已下的部分不用重来。":
    "Click Resume on the Downloads page to continue from the breakpoint; downloaded parts are kept.",
  "没下完的那几个可以在「下载」页重新开始。":
    "The unfinished ones can be restarted on the Downloads page.",
  " 个失败，可在「下载」页重试。": " failed; retry from the Downloads page.",
};
