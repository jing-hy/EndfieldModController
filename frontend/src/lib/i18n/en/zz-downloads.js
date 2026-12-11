// SPDX-License-Identifier: AGPL-3.0-only
// 「下载页」重写（第二基准轮 lane downloads）新增的英文词条。
// 独立成文件：i18n 用 import.meta.glob 合并 en/*.js，加词条不用改别人的片段。
export default {
  // 汇总卡的状态
  "状态读取失败": "Status unavailable",
  "正在读取下载状态…": "Reading download status…",
  "读不到下载状态（后端没响应）。点「重试」再来一次。":
    "Can't read the download status (the backend isn't responding). Click Retry.",
  // 队列卡
  "项在跑": "in progress",
  "已停滞": "Stalled for",
  "秒（线路没在动，可以「暂停」再「继续」换个线路）":
    "s (the route isn't moving; Pause then Resume to switch routes)",
  "已停滞（线路没在动，可以「暂停」再「继续」换个线路）":
    "Stalled (the route isn't moving; Pause then Resume to switch routes)",
  "这条线路打不开，正在自动换线路": "This route is unreachable; switching routes automatically",
  "线路很慢（还在动，耐心等一下或换个线路）":
    "The route is very slow (still moving — wait a bit or switch routes)",
  "等待中": "Waiting",
  // 下载 Mod 卡
  "下载全程在后台跑，切页不会中断。": "Downloads keep running in the background when you switch pages.",
  // 官方文件修复链
  "官方文件修复没起来": "Couldn't start the official file repair",
  "还没有官方基线，正在自动获取…": "No official baseline yet — fetching it automatically…",
  "个文件没补回，先不自动启动": "files still missing — not launching automatically",
};