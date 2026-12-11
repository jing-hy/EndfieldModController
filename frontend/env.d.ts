/// <reference types="vite/client" />

// 构建期注入的环境变量（正式包里 VITE_UI_DEMO 不存在，演示逻辑会被摇掉）。
interface ImportMetaEnv {
  readonly VITE_UI_DEMO?: string;
}

/** 构建期常量：演示构建为 true，正式构建为 false（见 vite.config.js 的 define）。 */
declare const __UI_DEMO__: boolean;
