// SPDX-License-Identifier: AGPL-3.0-only
// store.js 的类型声明：store 仍是 JS（逐步迁移），但 TS 侧要能安全访问它的形状。
import type { AppConfig, AppState } from "./domain/types";

export const PAGE_IDS: readonly string[];
export const SETTINGS_SECTIONS: readonly string[];
export const THEME_BASES: readonly string[];
export const THEME_ACCENTS: readonly string[];

export interface UiStore {
  ready: boolean;
  tab: string;
  theme: string;
  themeAccent: string;
  state: AppState;
  config: AppConfig;
  covers: Record<string, string>;
  demoCovers: Record<string, string> | null;
  demoPending: unknown;
  activeDownloads: number;
  depLogLines: unknown[];
  depSpeedBps: number;
  depModDlActive: boolean;
  settingsOpen: boolean;
  settingsSection: string;
  settingsMode: string;
  autoStartDeps: boolean;
  autoStartDepsNote: string;
  autoStartModDownload: boolean;
  autoStartOfficialRepair: boolean;
  autoStartOfficialNote: string;
  resumeLaunchAfterRepair: boolean;
  autoLaunchPending: boolean;
  conflictDialogOpen: boolean;
  conflictGroups: unknown[];
}

export const store: UiStore;

export function refreshState(): Promise<AppState | null>;
export function onStateRefreshed(hook: (state: AppState) => void): void;
export function normalizeTheme(base: unknown, accent: unknown): [string, string];
export function applyTheme(base: unknown, accent: unknown): [string, string];
export function currentTheme(): string;
export function currentAccent(): string;
export function setTheme(name: string): Promise<string>;
export function setThemeAccent(name: string): Promise<string>;
export function openSettings(section?: string): void;
export function closeSettings(): void;
export function showAbout(): void;
export function backToSettings(): void;
export function openConflictDialog(groups: unknown[]): void;
export function closeConflictDialog(): void;
