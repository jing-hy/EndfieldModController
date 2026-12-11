// 英文词典片段：设置页 + 说明（第二基准轮 lane settings 新增的键）。
// 约定：key = 中文原文，value = 英文；新增片段放在 lib/i18n/en/ 下，i18n.js 会自动合并。
// 只放**这次新加**的文案（其余在 en/settings.js 里已有）。
export default {
  "· 与官方不一致的文件会从官方 CDN 补回（进度在下载页可见）":
    "· Files that differ from the official version are fetched from the official CDN (progress is shown on the Downloads page)",
  "① 删除 staging（EndfieldModControllerManaged，即控制器生成的那份产物）":
    "① Delete the staging folder (EndfieldModControllerManaged — the output the controller generates)",
  "② 恢复可用的 d3dx_user.ini / XXMI 配置备份":
    "② Restore a usable d3dx_user.ini / XXMI config backup",
  "会下载最新的 ReShade 运行库并替换 d3d12.dll。": "Downloads the latest ReShade runtime and replaces d3d12.dll.",
  "会把游戏目录里所有**第三方插件文件移走**，然后与官方比对文件大小。":
    "Moves all **third-party plugin files** out of the game folder, then compares file sizes against the official listing.",
  "使用内置 XXMI/EFMI 时由程序自动管理": "Managed automatically while the built-in XXMI/EFMI is enabled",
  "保存失败": "Could not save",
  "次": "times",
  "正在读取镜像表…": "Reading the mirror list…",
  "点上面的按钮查询：Poser / 组件版本 / 完整性 / 初始化自检。":
    "Use the buttons above to query: Poser / component versions / integrity / init self-check.",
  "系统没有返回可用的选择框。你可以直接把路径粘贴到输入框里。":
    "The system returned no usable picker. You can paste the path straight into the field.",
  "这一层讲清了本程序做什么、进游戏后怎么用、出问题去哪反馈。设置里的每一项说明在「设置」那边。":
    "This section covers what this app does, how to use it in game, and where to report problems. Each setting's explanation lives under Settings.",
  "选不了路径": "Cannot pick a path",
  "默认关闭。开启后只绑 127.0.0.1，脚本 / AI 可以通过它切换页面、点开关、滚列表（接口说明见 docs/ui-automation.md）。":
    "Off by default. When enabled it binds 127.0.0.1 only; scripts / AI can switch pages, flip switches and scroll lists through it (see docs/ui-automation.md).",
};
