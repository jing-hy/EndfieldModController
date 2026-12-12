<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# FAQ

> Look here first; for step-by-step repair see "Troubleshooting" in the **[detailed docs](README.en.md)**.

## Editions and risk

**Q: How do Universal and Lite differ?**
Universal = everything in Lite **+ the ReShade quality chain + DLSS5 neural rendering**; those two are the only functional differences.
First-person is not one of them: Universal has a switch for it (a ReShade plug-in), while in Lite the **Poser page** gets you the same look.

**Q: What is the status of DLSS5 / ReShade?**
They carry a higher risk with the game and higher hardware requirements (DLSS5 needs RTX 20 series or newer). They are **no longer separately adapted or maintained**, and **not guaranteed to keep working in future versions**. If you only need outfit mods / jiggle / posing / the store, use **Lite** — the lowest risk.

**Q: How do I keep ReShade out entirely?**
Use Lite (no ReShade at all: never downloaded, installed or injected; leftovers in the game folder are backed up, moved away and restorable).
Already on Universal: turn on the **Disable all ReShade injections** master switch at the top of the Launch page — DLSS5 and first-person stop working along with it (reversible at any time).

**Q: The game crashes on launch / I got an anti-cheat warning?**
Switch to Lite first, which rules out the whole ReShade chain, then judge whether a mod itself is the problem.

## Launching and mods

**Q: Do I have to click One-click Launch twice?**
The first click starts the injector once (it has to generate its own config) and then asks you to click again; the second click really writes the injection library. The hint is shown once.

**Q: Many mods installed but nothing changes in game?**
Check the relevant switches (outfit / physics are independent) and keep only one mod per character; then run One-click Launch once to rebuild the controller (**there is no "Generate controller" button any more**).

**Q: `Ctrl+Alt+F9` does not bring up the in-game panel?**
Three conditions must hold: this game session was started from the manager's One-click Launch, XXMI is running, and EFMI is really injected into the game. The window also appears only after about 10 seconds of steady running — hotkeys do nothing during loading screens. The runtime log says why.

**Q: Self-check keeps reporting missing files?**
Your antivirus is likely quarantining them; the dialog names the exact file and the folder to whitelist.

**Q: I already have my own injector environment?**
Point Settings → Paths at it and disable "use built-in runtime".

**Q: The game crashes / closes while loading?**
The app produces a crash bundle with attribution: for mod resource conflicts it lists the two mods — untick one and relaunch; for other causes, attach the bundle to an issue.

## Other

**Q: Slow downloads / GitHub unreachable?**
Settings → Downloads, leave acceleration and line on auto; mirror downloads are verified against the release sha256 and retried on mismatch.

**Q: Grey placeholders on the character wall?**
The art is official, not shipped with the exe and never fetched behind your back. Use "download character art" at the top of the page; the task appears on the Downloads page and then works offline.

**Q: Can I install with no GitHub access at all?**
Yes. "Import dependency bundle…" on the Dependencies page takes `deps-bundle.zip` (QQ-group stopgap, not a regular update channel) and verifies the manifest and sha256 item by item. Components such as Poser can be installed offline from it too.

**Q: Where is the configuration? How do I move machines?**
The data root is **the folder the exe lives in** (`config.json` / `runtime\` / `library\` / `mod-backup\`). Copy the whole folder — just never put it in a read-only or temp folder.
