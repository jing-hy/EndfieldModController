// 英文词典片段：设置页 + 说明（第二基准轮 lane settings 新增的键）。
// 约定：key = 中文原文，value = 英文；新增片段放在 lib/i18n/en/ 下，i18n.js 会自动合并。
// 只放**这次新加**的文案（其余在 en/settings.js 里已有）。
export default {
  "· 与官方不一致的文件会从官方 CDN 补回（进度在下载页可见）":
    "· Files that differ from the official version are fetched from the official CDN (progress is shown on the Downloads page)",
  "会把游戏目录里所有**第三方插件文件移走**，然后与官方比对文件大小。":
    "Moves all **third-party plugin files** out of the game folder, then compares file sizes against the official listing.",
  "保存失败": "Could not save",
  "次": "times",
  "正在读取镜像表…": "Reading the mirror list…",
  "点上面的按钮查询：Poser / 组件版本 / 完整性 / 初始化自检。":
    "Use the buttons above to query: Poser / component versions / integrity / init self-check.",
  "系统没有返回可用的选择框。你可以直接把路径粘贴到输入框里。":
    "The system returned no usable picker. You can paste the path straight into the field.",
  "选不了路径": "Cannot pick a path",
};
