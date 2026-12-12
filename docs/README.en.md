<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# EndfieldModController — Detailed docs (English)

Current version **1.7.5** ｜ [Download](https://github.com/jing-hy/EndfieldModController/releases)

> Install, how every page works, and where to look when something breaks. Quick start: **[Home](../README.en.md)**; code: **[Contributor guide](../CONTRIBUTING.md)**.
> 中文: **[README.md](../README.md)** ｜ **[详细文档](README.detailed.md)**

---

## 1. Install and first launch

**Which file** ([Releases](https://github.com/jing-hy/EndfieldModController/releases)):

- `EndfieldModController-Lite.exe` — **Lite** (recommended): outfit mods / jiggle / posing / store downloads, with no ReShade at all (never downloaded, installed or injected; leftovers in the game folder are backed up and moved away);
- `EndfieldModController.exe` — **Universal**: **everything in Lite** + the ReShade quality chain + DLSS5 neural rendering. Those two are the only functional differences.

Both editions can share one folder and be swapped freely — they **share the same data root**; Lite never rewrites your ReShade switches, so switching back keeps them as-is.

> ⚠️ **DLSS5 and ReShade are no longer separately adapted or maintained**: they carry a higher risk with the game and higher hardware requirements (DLSS5 needs RTX 20 series or newer), and **they are not guaranteed to keep working in future versions**.
> If you only need outfits / jiggle / posing / the store, use Lite.
> First-person is not a difference: Universal gets it from a ReShade plug-in, while in Lite the **Poser page** gets you the same look.

> **The data root is the folder the exe lives in**: `config.json`, `runtime\`, `library\` and `mod-backup\` all sit next to the exe.
> Do not put it in a read-only folder such as `Program Files`, and not in a temp folder (cleaners would delete your mod library too). To move machines, copy the whole folder.

**First run**: place the exe → double-click (it asks for admin rights; the injector itself needs them) → click **One-click Launch**. The first run installs the runtime (verified).
The injector generates its own config on first run, so the app starts it once, closes it, and tells you to **click Launch again** — that second click is what really writes the injection library and starts the injector (the hint is not repeated).

In game: in Lite, outfit mods work directly; on Universal you can watch "successful NR frames" in the ReShade panel to see whether DLSS5 is alive (no guarantee that it works). A step-by-step tour runs on first launch.

When something breaks, check the **[FAQ](FAQ.en.md)** first (which edition, the panel not showing up, mods not taking effect, antivirus quarantine…); for step-by-step repair read the Troubleshooting section below.

## 2. Pages

Six tabs on the left; the gear at the bottom-left opens the **Settings** dialog.

### Outfit Mods

- **Import**: drop `.zip` / `.7z` / `.rar` anywhere in the window (drag out or Esc to cancel). Broken / encrypted / missing-volume archives get a readable reason and never leave half-extracted folders in `library\`.
- **Character detection**: guessed from the mod name and ini hints (Chinese names, community nicknames, official English codenames, pinyin; underscores, hyphens, spaces and case do not matter). When unsure it asks you to pick, or use "character unconfirmed" on the card later. The character table follows the official site and is refreshed in the background.
- **Card "⋯"**: change the mod's character / open its folder / rename / replace the preview image / remove from library.
- **Ticking a card saves immediately**, and one mod per character is enforced. **There is no "Generate controller" button** — the controller is rebuilt on every One-click Launch and whenever you flip a switch.
- **The "Outfit Mods" card** has two switches: `Enable outfit mods` (off = no skins at all; the Mods folder is cleared and you can turn it back on any time) and `Force-disable the one-mod-per-character rule` (off by default; two mods for one character often crash the game).
- **The "Library view" card**: `Character view` (group by character first, click through to that character's mods).
- Toolbar: `Rescan` + search box.

### Assist Mods

Mods that are not bound to a character: loading screens / wallpapers, hidden UI, watermark removal, shared prerequisites (e.g. wet-surface fixes, RabbitFX). They do not take part in outfit swapping, so they do not occupy character groups. Controls are the same (drop to import / tick / ⋯ / rescan / open the mod folder).

### Mod Store

Browse GameBanana: category and character filters, search, sorting; open a card for the detail page with big screenshots and the author; "Download" queues it.

- `Update index`: rebuilds the local store index (the list and the category counts come from it — click this first when "a mod disappeared").
- `Update all`: checks downloaded mods for new versions and queues them.
- `R18 tri-state`: show / blur / hide, remembered.

### Downloads

**The only place that shows progress**: URL downloads, the mod queue, downloaded items, character art, official-file repair and dependency downloads.

- The paste box takes one `http(s)` direct link per line; up to 4 tasks run in parallel and land in `runtime\_downloads\` first. Extractable archives are unpacked into the library and character-matched (same path as dropping a file).
- Files that are not archives, or archives that are broken: the file is **kept**, marked "needs manual extraction", with its path shown.
- Finished imports move to the "Downloaded" card (kept for this run, cleared on restart).

### Dependencies

Component status (green = present / red = missing). The main action is `Download and complete components`; next to it: `Rescan`, `Check and complete`, `Check status (no download)`, `Import dependency bundle…`, `Go to Downloads`.
`Import dependency bundle…` is for machines that cannot reach GitHub (`deps-bundle.zip`, distributed through the QQ group as a stopgap, not a regular update channel): the manifest, file presence and sha256 are verified item by item, and any failure means nothing is written.

### Launch

- **One-click Launch**: gate → built-in components → version table → VC++ → start the injector → follow the log → check the result. The current step is shown under the button; it does **not** start the game for you.
- **Hot reload**: appears on the right while the game is running.
- **8 injection switches** (5 in Lite): `Disable all ReShade injections` (master switch: DLSS5 and first-person become unavailable and existing ReShade injections are cleaned out of the game, restorable), `DLSS5 neural rendering`, `First-person view` (absent in Lite — use the Poser page for the same look), `Unified panel`, `Mod hotkey locking`, `Skin Mods`, `ShakingBreastManager`, `Endfield Poser`. Implemented by moving files, fully reversible.
- **Diagnostics & tools**: open the jiggle manager UI, open the Poser page, check/repair integrity, audit game-folder injections; on the right, the render API seen on the last launch (Vulkan / D3D12 is the usual reason outfit mods do nothing).
- **Runtime log**: follows the tail only when you are already at the bottom.

### Settings (gear at the bottom-left)

One dialog: the left column is 8 quick jumps, the right side is a single scrolling page.
**General** (language: 中文 / English, launch behaviour, log auto-cleanup) ｜ **Appearance** (light / dark plus a separate accent colour, custom background image and opacity) ｜ **Paths** (workspace / library / backup / game & launcher / component / runtime dirs) ｜ **Downloads** (proxy, acceleration, lines, GitHub mirrors) ｜ **Web service** (local UI automation API, **off by default**, applies immediately) ｜ **Maintenance** (runtime status, restore the game, clear and re-download dependencies, roll back controller output, fetch the official baseline, verify the original baseline, export diagnostics, check everything, update channel: stable / preview) ｜ **Debug** (environment, open log / data / program folders, clean logs, detailed probes) ｜ **About** (version & edition, license, project links, update check).

Bring your own injector environment: point Paths at it and turn off "use built-in runtime"; the app then neither downloads nor touches what you filled in.

> ⚠️ Never point the "Staging Mods folder" at the mod library itself or a parent / child of it — clearing the staging folder is an unconditional delete. The app detects the overlap and refuses to run.

## 3. In-game unified panel (both editions)

Mods bind different keys (`←`, `Ctrl+5`, `Alt 0`…) and often fight over the same one. The "Unified panel" switch on the Launch page hands the entry point to **the manager's own overlay window** (no ReShade involved, so Lite has it too): press **`Ctrl+Alt+F9`** in game to show / hide it; the hotkey is configurable in Settings.

- Three conditions must all hold: this game session was started from the manager's One-click Launch, XXMI is running, and EFMI's `d3d11.dll` is really injected into the game process. Launching the game by hand or a failed injection means no panel (the runtime log says why).
- The game must run steadily for about 10 seconds before the window appears — hotkeys do nothing during loading screens.
- Grouped by character / mod; every entry is a button that presses that mod's own key once. Click repeatedly to cycle; the panel does not close itself.
- **It does not lock your keys** (unless you turn on "Mod hotkey locking"): pressing the original key still works, and both can be mixed.
- **It shows no on/off state**: that state lives inside the game process; any "on/off" display would be made up.
- Translucent rounded window, draggable as a whole, position remembered; not in the taskbar; light / dark follows the theme.

## 4. Mod backups

Every newly imported mod is **copied in full** to the backup store (default `<data root>\mod-backup\`, configurable in Settings, empty = default): one folder per mod, uncompressed.

- **Append-only**: there is no code path that deletes or overwrites an existing backup; clean up by hand.
- Only mods that are not backed up yet are handled, so later launches take milliseconds; scanning and copying run in the background. A single failure is recorded and the batch continues.
- **The library is never touched**: it only reads `library\` and writes the backup store; overlapping folders make it refuse to run.
- Writes go to a temp folder first and are renamed on success, so a failure never leaves a half-backed-up copy.

## 5. Directory layout

```text
<folder with the exe>/
├─ config.json            settings (atomic writes; broken files are quarantined)
├─ library/               your mod library (the app only reads it)
├─ mod-backup/            append-only mod backups (relocatable)
└─ runtime/
   ├─ builtin/XXMI/       downloaded injector + injection library + outfit engine
   ├─ dlss5/              DLSS5 base and add-ons (ReShade base / *.addon64 / runtimes / shaders)
   ├─ reshade/            controller plug-ins and action list
   ├─ secondary_motion/   jiggle physics tool
   ├─ poser/              posing / MMD playback
   ├─ cache/              character art and other caches
   ├─ game_backup/<stamp>/  game-folder cleanup backups (restorable)
   ├─ backups/            engine / config history backups
   ├─ _downloads/         mod download staging
   ├─ _state/             runtime state (ui_api.json etc., removed on exit)
   ├─ logs/               logs and diagnostic bundles (logs/bundles/*.zip = crash bundles)
   └─ _update/            self-update downloads and leftovers
```

`library\` and `mod-backup\` are **your data**; no automatic cleanup touches them. Everything the controller produces carries the `MC_` prefix.

## 6. Troubleshooting

> Frequently asked questions are in the **[FAQ](FAQ.en.md)**; this section is the step-by-step repair guide.

### DLSS5 does not render frames

> These two (DLSS5 / ReShade) are **no longer separately adapted or maintained and are not guaranteed to work in
> future versions** — the steps below may still rescue them, but success is not promised.

1. Make sure `runtime\dlss5\` contains `nvngx_dlss.dll` and `nvngx_dlssnr.dll`; **keep the game folder on its original files**. `Failed to find NVSDK_NGX_D3D12_EvaluateFeature_C` in the log is normal — watch `EvaluateFeature hooked` next to it.
2. Open `runtime\dlss5\dlss5-feed.log` and check in order:
   - `motion vectors will be zero (still images only)` ⇒ the motion-vector source is missing; run the self-check again;
   - `could not open included file 'ReShade.fxh'` ⇒ the shader standard header is missing (an empty shader-texture folder is not enough either);
   - only `LaunchPad technique found (DISABLED)`, or no `opening D3D12 session` ⇒ the presets are not really active. **Exit the game completely before editing** (ReShade writes its in-memory state back on exit).
3. Fallback: in game press `Home` → effect list, click "move to top" once for `iMMERSE: Launchpad` and once for `DLSS5_Feed` (Launchpad above DLSS5_Feed), then exit normally so ReShade saves it.
4. A working log looks like: `opening D3D12 session` → `NVSDK_NGX_D3D12_Init -> 0x00000001 (Success)` → `frame N delivered`.

### Crashes / the game will not start

- A crash dialog saying "most likely caused by conflicting mod resources" ⇒ two mods overwrite the same resources. Untick one on the Outfit Mods page and relaunch.
- "Mod conflict risk found before launch" ⇒ a confirmation before the injector starts, with only two grounds: resource conflicts, and crash memory (this exact combination really crashed before). The default focus is "clean up first, do not launch".
- Check the newest crash bundle under `runtime\logs\bundles\` (the game's `Player.log`, dumps, module list and attribution). Causes already ruled out: two ReShade bases in the injection library at once, two mods for one character, a game folder missing `d3dcompiler_47.dll` / `vulkan-1.dll`, and "deploy the new nvngx" being on at the same time.

### Self-check complaints

- "Bundled components differ from the baseline" ⇒ the bundled ones are **re-extracted from the baseline automatically** (old files are kept as `*.bak-before-baseline-restore`); updatable components are never reverted. This damage is sneaky: the files are all there, but the game crashes in the GPU shader compiler tens of seconds after launch.
- A file keeps disappearing and reappearing ⇒ antivirus quarantine. When the same file is missing twice in a row while its group still has other files, a dialog before launch names **the exact file** and the folder to whitelist. Renaming it to `.disabled-by-mc` or moving it into `_disabled\` counts as deliberately disabled and is not misread.
- "Repair" and "One-click Launch" are **the same path** now: both self-heal (configs, assets, content, injection library).

### Other

- **Slow downloads / GitHub unreachable**: Settings → Downloads, leave acceleration and line on auto. Mirror downloads are verified against the sha256 published with the release and retried when it does not match.
- **Grey placeholders on the character wall**: the art is official, not shipped with the exe, and never fetched behind your back. Use "download character art" at the top of the page; the task shows up on the Downloads page and then works offline forever.
- **Posing does nothing**: make sure `CameraEFMICompatibility` is `1` in the `[endfield-enhancer]` section of `runtime\dlss5\ReShade.ini` (required to coexist with outfit mods); the toggle key is `F1`.
- **The physics tool asks for the game folder every time**: its own `game_data_dir` must be `<game folder>\SecondaryMotion` (the data folder, not the game root).

## 7. Announcements and status warnings

The app reads announcement files from the project repository; pushing them takes effect immediately, no release needed.

| Type | Behaviour |
| --- | --- |
| Announcement | Shown once after launch; dismissing marks it read and never blocks launching |
| Status warning (e.g. mass bans) | Shown on **every** One-click Launch, held for a few seconds, with three choices: restore configuration (default) / keep it but do not launch / launch anyway |

"Restore configuration" turns off every injection switch, rewrites the injection library from the new switches and runs the game-folder cleanup (backup first, then move). Everything can be undone from Settings; game-folder files come back via "Restore the game". Failed fetches are skipped silently and never slow the first screen down.

## 8. Game-folder cleanup / restore

Third-party injections in the game folder (loader proxies, plug-in data, ReShade leftovers) are **backed up first and then moved away**, under `runtime\game_backup\<stamp>\`.
A content-level check runs first: DLLs that do not look like injection payloads are left alone. Everything can be restored with one click from Settings.

## 9. Letting scripts / AI drive the UI

The app opens a local HTTP API bound to `127.0.0.1` only (Settings → Web service, **off by default**) that can switch pages, click switches, drag sliders and scroll lists. Port and token live in `runtime\_state\ui_api.json` and the file is removed on exit.

```powershell
python scripts\ui_ctl.py state            # current page and every clickable element
python scripts\ui_ctl.py tab settings     # switch to Settings
python scripts\ui_ctl.py find 壁纸        # find elements by text
```

Endpoints, actions, response fields and troubleshooting: **[ui-automation.md](ui-automation.md)**.

## 10. License and feedback

This project only **distributes and orchestrates** components, without modifying their sources; the full list and the disclaimer are in the **[main README](../README.en.md)**.
[Endfield Poser](https://github.com/OedoSoldier/Endfield-Poser) (posing / MMD playback) is **AGPL-3.0** and **not shipped in Releases**: a normal install downloads it from its official Release and runs its own installer (when the emergency offline bundle contains it, the full license text, copyright notice and source address are included).
This project itself is **AGPL-3.0-only**; see [LICENSE](../LICENSE).

Feedback: Settings → Maintenance → "Export diagnostics" bundles logs and device info; report via [Issues](https://github.com/jing-hy/EndfieldModController/issues) or the QQ group **1045239747** (verification answer `jing_hy`). Always include the symptoms (when, what you clicked, what you saw).
