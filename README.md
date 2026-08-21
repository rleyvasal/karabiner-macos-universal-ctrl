# Universal Ctrl for macOS (Karabiner-Elements)

Portable Karabiner-Elements rules for a **PC-style Ctrl layout** on any Mac.
Not a dump of a personal `~/.config/karabiner`, and not a Hammerspoon script.

| Rule | What it does |
| --- | --- |
| **Universal Ctrl** | Ctrl acts like Command in normal apps; terminals / remotes / VMs keep real Control |

Colemak-DH for the built-in MacBook keyboard is a **separate** repo:
[karabiner-macos-colemak-dh](https://github.com/rleyvasal/karabiner-macos-colemak-dh).
The two rules touch different keys (modifiers vs letters) and can both be enabled.

| What this repo is | What this repo is not |
| --- | --- |
| Portable rule + generator | Your machine UUID / editor path |
| Safe install into an existing profile | A clone-over of the whole config dir |
| Empty `devices[]` example profile | Your USB keyboard product IDs |
| Karabiner-Elements complex modification | Hammerspoon / `init.lua` |

---

## Requirements

- macOS
- [Karabiner-Elements](https://karabiner-elements.pqrs.org/) installed and granted Input Monitoring / DriverKit permissions

---

## Install on another machine (or a fresh clone)

```sh
git clone https://github.com/rleyvasal/karabiner-macos-universal-ctrl.git
cd karabiner-macos-universal-ctrl
./tools/install.sh --merge --reload
```

`--merge` applies the rule in the active Karabiner profile. No UI step. It
**preserves** `machine_specific`, `devices`, `virtual_hid_keyboard`, and any
other rules (including Colemak-DH), and writes a timestamped backup next to
`karabiner.json`.

### Option B — asset only (enable in the Karabiner UI)

```sh
./tools/install.sh
```

Then **Complex Modifications → Add rule** and enable:

- **Universal Ctrl — PC-style layout for macOS**

This path does **not** modify `karabiner.json`.

### Option C — portable full template (empty / new configs)

```sh
./tools/install.sh --full-config --reload
```

Writes the public `karabiner.json` template (Universal Ctrl, empty `devices`,
ANSI virtual keyboard). If a live config already exists, its `machine_specific`
block and local `devices` are kept. Prefer **`--merge`** if you already
customize other complex modifications.

### Environment

| Variable | Default | Purpose |
| --- | --- | --- |
| `KARABINER_CONFIG_DIR` | `~/.config/karabiner` | Override install target (useful for tests) |

```sh
./tools/install.sh --help
```

---

## What Universal Ctrl does

### Normal apps

- **PC bottom row on Apple keyboards** (see below): leftmost key is Ctrl
- `Ctrl` acts as `Cmd` (copy/paste, save, quit chords, etc.)
- PC-style word / paragraph / Home-End navigation
- `Alt+Tab` / `Alt+Shift+Tab` → app switcher (Alt = key next to space)
- `Ctrl+Tab` → next tab (see [Design notes](#design-notes))
- `Alt+F4` → quit app
- `Ctrl+Shift+Esc` → Activity Monitor
- Hold **Win** then **Ctrl** → real `Ctrl+Cmd` escape hatch
  (on Apple row: physical Option + Fn)

### Terminal apps

- PC **Ctrl** position stays real Control (readline, tmux, …)
- On non-Apple keyboards, physical `Cmd` is also mapped to Control
- `Ctrl+Shift+C` / `Ctrl+Shift+V` → copy / paste

### Remote desktop & VMs

- PC **Ctrl** stays real Control; Win/Alt stay in PC positions on Apple row
- On non-Apple keyboards, physical `Cmd` → Control (legacy)
- `Alt+Tab` is **not** remapped (passed through to the remote)
- Right Ctrl normalized to Left Ctrl for more reliable remote shortcuts

### PC bottom row (Apple keyboards only)

MacBook / Magic Keyboard physical keys are remapped to a PC laptop row so
stickers and muscle memory match Windows/Linux:

| Position | Physical Mac key | Acts as | Sticker |
| --- | --- | --- | --- |
| 1 | Fn / Globe | **Ctrl** (→ Cmd in normal apps) | Ctrl |
| 2 | Control | **Fn** | Fn |
| 3 | Option | **Win** (Command) | Win |
| 4 (by space) | Command | **Alt** (Option) | Alt |

Right Option/Command are mirrored. **External PC keyboards are not
changed** (they already send Ctrl / Win / Alt in the right order).

### Editors (VS Code / VSCodium / Cursor)

A few chords stay real Control: `Ctrl+Space`, `Ctrl+Shift+Up` / `Down`
(multi-cursor).

### Notebook cut cell (`Ctrl+Shift+-`)

`Ctrl+Shift+-` stays **real Control** in normal apps (editors **and**
browsers). That matches VS Code / Monaco notebook “cut cell” and avoids
browser zoom (`Cmd+-` / `Cmd+_`) when Universal Ctrl would otherwise turn
the chord into Command. Used by VS Code notebooks and browser notebook UIs
such as Solveit.

---

## Shortcut map (normal apps)

| Input (PC labels on Apple row) | Result |
| --- | --- |
| `Ctrl+…` (leftmost / Fn key) | Same as `Cmd+…` |
| `Ctrl+Left` / `Right` | Move by word |
| `Ctrl+Shift+Left` / `Right` | Select by word |
| `Ctrl+Up` / `Down` | Move by paragraph |
| `Ctrl+Backspace` / `Delete` | Delete word |
| `Home` / `End` (+ Shift / Ctrl) | Line / document navigation |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Next / previous tab |
| `Ctrl+PageUp` / `PageDown` | Browser-style tab switch |
| `Alt+Tab` / `Alt+Shift+Tab` | App switcher (key next to space) |
| `Alt+\`` / `Alt+Shift+\`` | Cycle windows of front app |
| `Ctrl+\`` / `Ctrl+Shift+\`` | Toggle / new terminal (real Ctrl) |
| `Win+Space` (physical Option) | Spotlight / system Cmd+Space |

---

## Repository layout

```text
assets/complex_modifications/universal_ctrl.json  # importable “Add rule” asset
tools/generate_universal_ctrl.py                  # source of truth
tools/install.sh                                  # asset / --merge / --full-config
karabiner.json                                    # portable example (no machine state)
README.md
```

Regenerate after editing the generator:

```sh
python3 tools/generate_universal_ctrl.py
# or re-run ./tools/install.sh
```

| Published field | Included? |
| --- | --- |
| Universal Ctrl rule | Yes |
| `virtual_hid_keyboard`: ANSI | Yes (harmless default) |
| `devices` | Empty list — no vendor/product IDs |
| `machine_specific` | **Omitted** — per-machine only |

On each Mac, Karabiner will create or keep its own `machine_specific` (device
UUIDs, external editor path, etc.). Install modes never overwrite that block
with repo content.

---

## Updating on a machine that already uses this

```sh
cd /path/to/karabiner-macos-universal-ctrl
git pull
./tools/install.sh --merge --reload
# or asset-only:
./tools/install.sh
```

If you use the asset-only path, after `install.sh` you may need to remove and
re-add the rule in the UI, **or** switch to `--merge` so the selected profile
stays in sync automatically.

---

## Design notes

### Why Alt+Tab instead of Cmd+Tab?

After `Ctrl → Cmd`, PC Ctrl and Win both can look like Command to later
rules. This layout follows PC conventions:

- **Alt+Tab** → app switcher (Alt is next to space on the Apple PC row)
- **Ctrl+Tab** → next tab

### Escape hatch

On the **Apple PC row**: hold **Win** (physical Option) then **Ctrl**
(physical Fn) + key → real `Ctrl+Cmd+…` (lock screen, emoji, etc.).

On **other keyboards**: hold physical Command, then Control + key.

### PC bottom row scope

Position swaps use `device_if` for Apple vendor id `1452` **or**
`is_built_in_keyboard`. Third-party PC keyboards are left alone.

Apply stickers left-to-right: **Ctrl · Fn · Win · Alt**.

### Customizing apps

In `tools/generate_universal_ctrl.py`:

- `TERMINAL_BUNDLES` — real Ctrl + Cmd→Ctrl (non-Apple / legacy)
- `REMOTE_VM_BUNDLES` / `REMOTE_VM_PATHS` — same, plus Alt+Tab passthrough
- `EDITOR_BUNDLES` — IDE exceptions (IntelliSense, multi-cursor)
- Notebook cut cell (`Ctrl+Shift+-`) is global outside passthrough apps
  (not limited to `EDITOR_BUNDLES`) so browser Monaco UIs get it too
- `APPLE_KEYBOARD_VENDOR_ID` / `with_apple_keyboard()` — PC bottom row

---

## Rollback

`--merge` and `--full-config` create backups when a live file exists:

```sh
cp ~/.config/karabiner/karabiner.json.bak-pre-universal-ctrl-YYYYMMDD-HHMMSS \
   ~/.config/karabiner/karabiner.json
```

Then reload Karabiner (or run install again with `--reload` after restoring).

---

## Known limitations

- JetBrains / Sublime / etc. are not in the editor exception list yet — add
  bundle IDs under `EDITOR_BUNDLES` if needed.
- `Ctrl+Up`/`Down` is paragraph navigation globally outside passthrough apps;
  some editors use those chords differently.
- Nested input grabbers inside VMs can still swallow keys; focus the VM app.

---

## License

Use and adapt freely for your own machines. If you publish a fork, keep the
distinction between **portable rules** and **local machine state** so others
can install safely.
