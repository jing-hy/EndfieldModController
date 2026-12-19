// SPDX-License-Identifier: AGPL-3.0-only
// 拖放导入 Mod：**照抄旧 web/app.js 的实现**（分块上传是关键 —— 一次性把整包 base64
// 丢给 pywebview 会先卡住再闪退，2026-10-01 实测过）。
import { call } from "./bridge.js";
import { showAlert, showModalDialog, showProgressToast, hideProgressToast } from "./dialog.js";
import { setStatus } from "./status.js";
import { t } from "./i18n.js";

const CHUNK = 1024 * 1024;

/** Mod 库目录（用于"手动解压该放哪"的提示）。拿不到就返回空串，调用方给兜底文案。 */
async function libraryDir() {
  try {
    // ⚠️ 用后端的 `log()`（它返回 `{library, staging, runtime, controller, reshade}` 的
    // **解析好的真实路径**）。不要自己拼 `data_root + library_dir` ——
    // `get_state` 里没有 `library` 字段，而配置里的 `library_dir` 可能是相对路径。
    const dirs = await call("log");
    return String((dirs && dirs.library) || "");
  } catch (e) {
    return "";
  }
}

export function dragHasFiles(event) {
  const types = event.dataTransfer && event.dataTransfer.types;
  return !!types && Array.prototype.indexOf.call(types, "Files") >= 0;
}

// 分块调用：单块 1 MB，用 FileReader 转 base64（别用 String.fromCharCode(...big) —— 会爆栈）
function sliceToBase64(file, start, end) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(reader.error || new Error(t("读取失败")));
    reader.onload = () => {
      const text = String(reader.result || "");
      resolve(text.slice(text.indexOf(",") + 1));
    };
    reader.readAsDataURL(file.slice(start, end));
  });
}

export async function importDroppedFile(file, { onDone, onNeedConfirm } = {}) {
  if (!file) return;
  if (!/\.(zip|7z|rar)$/i.test(file.name)) {
    // ⚠️ **"不支持"也要给出目标库地址**（2026-10-03 用户：「下载或拖入**解压失败或不支持**
    // 没有弹出**目标库和文件原位置**，让用户手动解压」）。
    // 这条在前端就拦下了（还没发给后端），所以用户拖的那个包**就在他自己手上**，
    // 缺的只是"该解压到哪" —— 那就是 Mod 库。
    hideProgressToast("import");
    const libPath = await libraryDir();
    const choice = await showModalDialog({
      title: t("无法自动导入"),
      message: [
        `${t("文件：")}${file.name}`,
        t("只支持 .zip / .7z / .rar。"),
        "",
        t("**应该解压到**（把 Mod 文件夹放这里）："),
        `  ${libPath || t("（Mod 库目录）")}`,
        "",
        t("手动：解压后取出 Mod 文件夹")
          + t("（套了多层就只留最外层），放进上面目录。")
          + t("回来点「重新扫描」。"),
      ].join("\n"),
      okText: t("知道了"), showCancel: false,
      extraButtons: libPath ? [{ text: t("打开 Mod 库"), value: "lib" }] : [],
    });
    if (choice === "lib" && libPath) {
      try { await call("open_path_in_explorer", libPath, true); } catch (e) { /* 忽略 */ }
    }
    return;
  }
  try {
    showProgressToast("import", `${t("准备导入")} ${file.name} …`);
    const begin = await call("import_mod_begin", file.name);
    if (!begin || !begin.ok) {
      hideProgressToast("import");       // 失败也要撤掉进度，否则界面停在"准备导入…"
      await showAlert(t("导入 Mod"), (begin && begin.message) || t("导入失败"));
      return;
    }
    let sent = 0;
    while (sent < file.size) {
      const end = Math.min(sent + CHUNK, file.size);
      const part = await call("import_mod_chunk", begin.token, await sliceToBase64(file, sent, end));
      if (!part || !part.ok) {
        // ⚠️⚠️ **"卡在那里不动"的一半在这里**（2026-10-03 用户：「mod 超过 600mb 就显示
        // 请手动解压放入，**但是动态还一直卡在那里**」）。
        // 后端超限时只回了一句错误，前端虽然 `return` 了，但**那条自我更新的进度提示
        // 没有撤掉**（`hideProgressToast("import")` 只在成功路径上调）⇒ 进度条永远停在
        // 超限那一刻，看起来就是"卡死"。现在：**任何失败分支都先把进度提示撤掉**。
        hideProgressToast("import");
        await showAlert(t("导入 Mod"), (part && part.message) || t("传输失败"));
        return;
      }
      sent = end;
      // 用**一条会自我更新**的进度提示：原来这里是 setStatus，而 setStatus 带 toast，
      // 于是每 1MB 弹一条、大包连弹上百条（用户反馈的"弹出来一堆动态"）。
      const pct = Math.floor((sent * 100) / Math.max(file.size, 1));
      showProgressToast("import", `${t("正在上传")} ${file.name}${t("：")}${pct}%${t("（")}${(sent / 1048576).toFixed(1)} MB${t("）")}`);
      setStatus(`${t("正在上传")} ${file.name}${t("：")}${pct}%`);
    }
    showProgressToast("import", `${t("正在解压并识别角色")}${t("：")}${file.name} …`);
    setStatus(`${t("正在解压并识别角色")}${t("：")}${file.name} …`);
    const result = await call("import_mod_finish", begin.token);
    if (!result || !result.ok) {
      hideProgressToast("import");       // 失败也要撤掉进度，否则停在"正在解压…"
      const srcPath = String((result && result.source_path) || "");
      const targetDir = String((result && result.target_dir) || "");
      const extraButtons = [];
      if (srcPath) extraButtons.push({ text: t("打开压缩包位置"), value: "src" });
      if (targetDir) extraButtons.push({ text: t("打开 Mod 库"), value: "lib" });
      const choice = await showModalDialog({
        title: t("导入 Mod"),
        message: (result && result.message) || t("导入失败"),
        okText: t("知道了"),
        showCancel: false,
        extraButtons,
      });
      if (choice === "src" && srcPath) {
        try { await call("open_path_in_explorer", srcPath); } catch (e) { /* 忽略 */ }
      } else if (choice === "lib" && targetDir) {
        try { await call("open_path_in_explorer", targetDir, true); } catch (e) { /* 忽略 */ }
      }
      return;
    }
    hideProgressToast("import");   // 收尾：把进度提示撤掉
    if (result.duplicate) {
      await showAlert(t("已在 Mod 库中"), result.message || `${t("「")}${result.name}${t("」与库里已有内容完全相同，跳过重复入库。")}`);
      return;
    }
    if (onDone) await onDone(result);
    if (result.need_confirm && result.mod_id) {
      // ⚠️⚠️ **B12：识别不出角色时直接推角色选择窗**（2026-10-03 补回归）。
      // 0.9.5（`app.js:1085-1090`）：`result.need_confirm` ⇒ `startCharacterCheck(mod_id)`
      // **直接把选择窗推给用户**，当场就能归好类。
      // 换代后这里只弹一句"你可以稍后点 ⋯→更换归属" —— 把一步能做完的事推给了用户，
      // 而用户 2026-10-03 反馈过「拖进去不弹窗」正是这类问题的变体。
      // 这里回调给调用方（页面）去开 `CharacterPickerDialog`；拿不到回调才退回提示框。
      if (onNeedConfirm) {
        await onNeedConfirm(result);
      } else {
        await showModalDialog({
          title: t("归到哪个角色？"),
          message: `${t("已导入「")}${result.name}${t("」，角色没认出来。")}\n\n` +
            t("去 Mod 库页用「⋯ → 更改角色」设定。"),
          okText: t("知道了"), showCancel: false,
        });
      }
    } else if (result.group) {
      await showAlert(t("导入 Mod"), `${t("已导入「")}${result.name}${t("」，识别为「")}${result.group}${t("」。")}`);
    } else {
      await showAlert(t("导入 Mod"), result.warning || `${t("已导入「")}${result.name}${t("」。")}`);
    }
  } catch (err) {
    // ⚠️ **任何异常都要撤掉进度提示** —— 这是"动态一直卡在那里"的最后一道兜底：
    // 进度 toast 是 sticky 的（同一 key 只占一条、不会自己消失），不主动撤就会一直挂着。
    hideProgressToast("import");
    await showAlert(t("导入 Mod"), `${t("导入失败")}${t("：")}${(err && err.message) || err}`);
  }
}
