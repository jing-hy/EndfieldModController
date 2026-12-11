// SPDX-License-Identifier: AGPL-3.0-only
// dialog.js 的类型声明（对话框/提示：返回的是"用户的选择"，类型按调用方需要放宽）。

export interface DialogInput {
  label?: string;
  value?: string;
  placeholder?: string;
  maxlength?: number;
}

export interface DialogButton {
  text: string;
  value: string;
}

export interface ModalOptions {
  title: string;
  message: string;
  okText?: string;
  cancelText?: string;
  focusCancel?: boolean;
  showCancel?: boolean;
  requireText?: string;
  input?: DialogInput;
  extraButtons?: DialogButton[];
  /** 强制停留 N 秒：倒计时结束前所有按钮都不可点（破坏性动作读清楚再点）。 */
  holdSeconds?: number;
}

/** 确认框返回 boolean；输入框/多按钮返回用户输入或按钮值；取消返回 false/null。 */
export function showModalDialog(options: ModalOptions): Promise<any>;
export function showAlert(title: string, message?: string): Promise<void>;
export function showToast(message: string, tone?: string): void;
export function showConfirm(title: string, message: string, okText?: string, cancelText?: string): Promise<boolean>;
export function showError(title: string, message: string): Promise<void>;
/** 进度提示：按 key 复用同一个 toast（同一动作重复触发不叠加），结束用 hideProgressToast。 */
export function showProgressToast(key: string, text: string): void;
export function hideProgressToast(key: string): void;
