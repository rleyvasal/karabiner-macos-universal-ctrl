# Karabiner-Elements Universal Ctrl for MacOS config

Personal macOS config implementing a **PC-style "universal Ctrl" layout** — Ctrl
behaves like it does on Windows/Linux, with context-aware exceptions for
terminals and remote-desktop apps.

## What's here

- `karabiner.json` — the whole config. One complex-modification rule,
  **"Universal Ctrl layout v3"**, does everything via native
  `frontmost_application_*` conditions (no Hammerspoon, no external variables).
- `assets/complex_modifications/` — rule sources shown in Karabiner's
  "Add rule" UI.

## Behavior summary

| Context | Ctrl | Cmd | Notable |
|---|---|---|---|
| Normal apps | acts as Cmd | native | PC Home/End/word-nav, Alt+F4→Cmd+Q, Opt+Tab→Cmd+Tab |
| Terminals + remote-desktop apps (18-bundle list) | stays Ctrl | **also acts as Ctrl** | Cmd+C = SIGINT; copy = Ctrl+Shift+C (Linux-style) |
| Remote-desktop apps (9-bundle list) | right-Ctrl normalized to left-Ctrl | — | Opt+Tab passes through as real Alt+Tab to the remote host |

## Design notes / gotchas

- **Right-Ctrl → left-Ctrl normalization (remote apps):** RustDesk's macOS
  client drops the *right* Control usage when relaying to a Windows peer in map
  mode — Ctrl+C arrives as a bare `c`. Karabiner rewrites right-Ctrl to
  left-Ctrl in those apps so it survives. (The companion ZMK keyboard fix emits
  left-Ctrl at the firmware level so it also works without Karabiner in the loop.)
- **Bundle lists are duplicated inline** across ~12 manipulators and have
  drifted before — if you add an app to one context, check the others.
- **Hammerspoon was retired** (2026-07); its old `ctrl_passthrough` variable
  plumbing was removed. Everything is native Karabiner now.

## Install on a new machine

```sh
git clone <this-repo> ~/.config/karabiner
```

Then quit and relaunch Karabiner-Elements (or restart the
`karabiner_grabber`) so it reloads `karabiner.json`.
