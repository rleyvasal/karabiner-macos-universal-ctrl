#!/usr/bin/env python3
"""Generate the Universal Ctrl Karabiner rule (public-repo source of truth).

Writes:
  - assets/complex_modifications/universal_ctrl.json  (importable “Add rule” asset)
  - karabiner.json  (portable example profile — no machine_specific / device IDs)

Also supports merging the rule into a live config without clobbering local state:

  python3 tools/generate_universal_ctrl.py
  python3 tools/generate_universal_ctrl.py --merge-into ~/.config/karabiner/karabiner.json
"""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "karabiner.json"
ASSETS_PATH = ROOT / "assets" / "complex_modifications" / "universal_ctrl.json"

RULE_DESCRIPTION = (
    "Universal Ctrl layout (PC-style nav, Ctrl=Cmd, terminal + remote/VM passthrough)"
)
ASSET_TITLE = "Universal Ctrl — PC-style layout for macOS"

# ---------------------------------------------------------------------------
# App lists
# ---------------------------------------------------------------------------

TERMINAL_BUNDLES = [
    r"^com\.apple\.Terminal$",
    r"^com\.mitchellh\.ghostty$",
    r"^com\.googlecode\.iterm2$",
    r"^dev\.warp\.",
    r"^net\.kovidgoyal\.kitty$",
    r"^org\.alacritty$",
    r"^com\.github\.wez\.wezterm$",
    r"^co\.zeit\.hyper$",
    r"^org\.tabby$",
]

REMOTE_VM_BUNDLES = [
    r"^com\.carriez\.rustdesk$",
    r"^com\.microsoft\.rdc\.",
    r"^com\.teamviewer\.",
    r"^com\.anydesk\.",
    r"^com\.realvnc\.",
    r"^com\.parallels\.desktop",
    r"^com\.vmware\.fusion",
    r"^org\.virtualbox\.app\.",
    r"^com\.utmapp\.UTM$",
    r"^com\.citrix\.",
]

REMOTE_VM_PATHS = [
    r"^/Applications/RustDesk\.app/",
    r"^/Applications/Microsoft Remote Desktop\.app/",
    r"^/Applications/TeamViewer\.app/",
    r"^/Applications/AnyDesk\.app/",
]

# Apps where Ctrl should stay real Ctrl, and Cmd is remapped to Ctrl.
PASSTHROUGH_BUNDLES = TERMINAL_BUNDLES + REMOTE_VM_BUNDLES

# Editors that need a few native Ctrl shortcuts preserved after Ctrl→Cmd.
EDITOR_BUNDLES = [
    r"^com\.vscodium",
    r"^com\.microsoft\.VSCode",
    r"^com\.cursor\.",
    r"^com\.todesktop\.",  # Cursor / VS Code forks via ToDesktop
]

# Apple Inc. (0x05AC). PC bottom-row position swaps apply only here so
# external PC keyboards (already Ctrl/Win/Alt) are not inverted.
APPLE_KEYBOARD_VENDOR_ID = 1452


# ---------------------------------------------------------------------------
# Condition helpers
# ---------------------------------------------------------------------------


def app_if(bundles: list[str], paths: list[str] | None = None) -> dict:
    cond: dict = {
        "type": "frontmost_application_if",
        "bundle_identifiers": list(bundles),
    }
    if paths:
        cond["file_paths"] = list(paths)
    return cond


def app_unless(bundles: list[str], paths: list[str] | None = None) -> dict:
    cond: dict = {
        "type": "frontmost_application_unless",
        "bundle_identifiers": list(bundles),
    }
    if paths:
        cond["file_paths"] = list(paths)
    return cond


def if_apple_keyboard() -> dict:
    """Match built-in Mac keyboards and Apple external keyboards (OR)."""
    return {
        "type": "device_if",
        "identifiers": [
            {"vendor_id": APPLE_KEYBOARD_VENDOR_ID, "is_keyboard": True},
            {"is_built_in_keyboard": True},
        ],
    }


def with_apple_keyboard(conditions: list[dict] | None = None) -> list[dict]:
    """AND device_if(Apple) with optional app conditions."""
    out: list[dict] = [if_apple_keyboard()]
    if conditions:
        out.extend(conditions)
    return out


def unless_passthrough() -> list[dict]:
    return [app_unless(PASSTHROUGH_BUNDLES, REMOTE_VM_PATHS)]


def if_passthrough() -> list[dict]:
    return [app_if(PASSTHROUGH_BUNDLES, REMOTE_VM_PATHS)]


def if_remote_vm() -> list[dict]:
    return [app_if(REMOTE_VM_BUNDLES, REMOTE_VM_PATHS)]


def unless_remote_vm() -> list[dict]:
    return [app_unless(REMOTE_VM_BUNDLES, REMOTE_VM_PATHS)]


def if_terminal() -> list[dict]:
    return [app_if(TERMINAL_BUNDLES)]


def if_editor() -> list[dict]:
    return [app_if(EDITOR_BUNDLES)]


# ---------------------------------------------------------------------------
# Manipulator helpers
# ---------------------------------------------------------------------------


def basic(
    description: str,
    *,
    key: str,
    mandatory: list[str] | None = None,
    optional: list[str] | None = None,
    to_key: str | None = None,
    to_modifiers: list[str] | None = None,
    shell_command: str | None = None,
    conditions: list[dict] | None = None,
) -> dict:
    """Build a basic manipulator. Caps Lock is always allowed unless optional is 'any'."""
    from_mods: dict = {}
    if mandatory:
        from_mods["mandatory"] = list(mandatory)
    if optional is None:
        from_mods["optional"] = ["caps_lock"]
    else:
        from_mods["optional"] = list(optional)

    manip: dict = {
        "description": description,
        "type": "basic",
        "from": {"key_code": key, "modifiers": from_mods},
    }

    if shell_command is not None:
        manip["to"] = [{"shell_command": shell_command}]
    else:
        event: dict = {"key_code": to_key or key}
        if to_modifiers is not None:
            event["modifiers"] = list(to_modifiers)
        manip["to"] = [event]

    if conditions:
        manip["conditions"] = deepcopy(conditions)
    return manip


# ---------------------------------------------------------------------------
# Rule definition
# ---------------------------------------------------------------------------


def build_manipulators() -> list[dict]:
    m: list[dict] = []

    # --- Remote / VM normalization ----------------------------------------
    m.append(
        basic(
            "Remote/VM: Right Ctrl → Left Ctrl",
            key="right_control",
            optional=["any"],
            to_key="left_control",
            conditions=if_remote_vm(),
        )
    )

    # --- PC bottom row on Apple keyboards only ----------------------------
    # Physical Mac LTR:  Fn | Ctrl | Opt | Cmd | Space
    # PC laptop LTR:     Ctrl| Fn  | Win | Alt | Space
    #
    # Complex mods do not re-process their own output, so each physical key
    # is mapped to its *final* role (Fn→Cmd/Ctrl, not Fn→Control→Cmd).
    # External PC boards are excluded (already Ctrl/Win/Alt by position).

    # Pos2: physical Control → Fn
    m.append(
        basic(
            "PC row: physical Ctrl → Fn",
            key="left_control",
            optional=["any"],
            to_key="fn",
            conditions=with_apple_keyboard(),
        )
    )
    m.append(
        basic(
            "PC row: physical Right Ctrl → Fn",
            key="right_control",
            optional=["any"],
            to_key="fn",
            conditions=with_apple_keyboard(),
        )
    )
    # Pos3: physical Option → Command (Windows/Meta)
    m.append(
        basic(
            "PC row: physical Opt → Win (Cmd)",
            key="left_option",
            optional=["any"],
            to_key="left_command",
            conditions=with_apple_keyboard(),
        )
    )
    m.append(
        basic(
            "PC row: physical Right Opt → Win (Cmd)",
            key="right_option",
            optional=["any"],
            to_key="right_command",
            conditions=with_apple_keyboard(),
        )
    )
    # Pos4: physical Command → Option (Alt, next to space)
    m.append(
        basic(
            "PC row: physical Cmd → Alt (Opt)",
            key="left_command",
            optional=["any"],
            to_key="left_option",
            conditions=with_apple_keyboard(),
        )
    )
    m.append(
        basic(
            "PC row: physical Right Cmd → Alt (Opt)",
            key="right_command",
            optional=["any"],
            to_key="right_option",
            conditions=with_apple_keyboard(),
        )
    )

    # Pos1: Fn/Globe → PC Ctrl (final role; see note above)
    # Escape: hold Win-position (logical Cmd) then Fn → real Ctrl+Cmd
    m.append(
        basic(
            "PC row: Win then Ctrl(Fn) = real Ctrl+Cmd",
            key="fn",
            mandatory=["command"],
            optional=["any"],
            to_key="left_control",
            to_modifiers=["left_command"],
            conditions=with_apple_keyboard(),
        )
    )
    m.append(
        basic(
            "PC row: Fn/Globe = Cmd (Ctrl position)",
            key="fn",
            optional=["any"],
            to_key="left_command",
            conditions=with_apple_keyboard(unless_passthrough()),
        )
    )
    m.append(
        basic(
            "PC row: Fn/Globe = Ctrl in terminal/remote/VM",
            key="fn",
            optional=["any"],
            to_key="left_control",
            conditions=with_apple_keyboard(if_passthrough()),
        )
    )

    # Escape hatch on non-Apple boards (and leftover physical Ctrl): hold
    # Command, then Control → real Ctrl+Cmd (lock screen, emoji, etc.)
    m.append(
        basic(
            "Cmd then Ctrl = real Ctrl+Cmd",
            key="left_control",
            mandatory=["command"],
            optional=["any"],
            to_key="left_control",
            to_modifiers=["left_command"],
        )
    )
    m.append(
        basic(
            "Cmd then Right Ctrl = real Ctrl+Cmd",
            key="right_control",
            mandatory=["command"],
            optional=["any"],
            to_key="left_control",
            to_modifiers=["left_command"],
        )
    )

    # --- Terminal / IDE helpers (run before general Ctrl→Cmd) --------------
    # These match on *command* because by the time Tab/etc. is seen, held
    # Ctrl has already been rewritten to Cmd by the main remap… except these
    # are evaluated against the post-modifier state of other keys.
    # In practice: physical Ctrl is remapped at key level, so Ctrl+X arrives
    # as Cmd+X. Specific Cmd+X rules below fire before bare Cmd use.
    m.append(
        basic(
            "Ctrl+Shift+` = new terminal",
            key="grave_accent_and_tilde",
            mandatory=["command", "shift"],
            to_modifiers=["left_control", "left_shift"],
        )
    )
    m.append(
        basic(
            "Ctrl+` = toggle terminal",
            key="grave_accent_and_tilde",
            mandatory=["command"],
            to_modifiers=["left_control"],
        )
    )
    # Shift variant first so reverse cycle is not lost if optional modifiers change.
    m.append(
        basic(
            "Alt+Shift+` = cycle windows reverse",
            key="grave_accent_and_tilde",
            mandatory=["option", "shift"],
            to_modifiers=["left_command", "left_shift"],
        )
    )
    m.append(
        basic(
            "Alt+` = cycle windows of same app",
            key="grave_accent_and_tilde",
            mandatory=["option"],
            to_modifiers=["left_command"],
        )
    )

    # --- Notebook / editor exceptions ------------------------------------
    # Ctrl+Shift+- is notebook "cut cell" in VS Code and many browser
    # notebook UIs (Solveit/Monaco, Jupyter-style). After Ctrl→Cmd it would
    # arrive as Cmd+Shift+-/Cmd+_, which browsers also treat as zoom-out.
    # Keep real Control everywhere except terminal/remote/VM passthrough.
    m.append(
        basic(
            "Ctrl+Shift+- stays Ctrl+Shift+- (notebook cut cell)",
            key="hyphen",
            mandatory=["command", "shift"],
            to_modifiers=["left_control", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    # --- Editor exceptions (VS Code / Cursor / VSCodium) ------------------
    m.append(
        basic(
            "Editor: Ctrl+Shift+Up stays Ctrl+Shift+Up",
            key="up_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_control", "left_shift"],
            conditions=if_editor(),
        )
    )
    m.append(
        basic(
            "Editor: Ctrl+Shift+Down stays Ctrl+Shift+Down",
            key="down_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_control", "left_shift"],
            conditions=if_editor(),
        )
    )
    m.append(
        basic(
            "Editor: Ctrl+Space = IntelliSense / completion",
            key="spacebar",
            mandatory=["command"],
            to_modifiers=["left_control"],
            conditions=if_editor(),
        )
    )

    # --- Tab switching (PC-style; takes over physical Cmd+Tab too) --------
    # Intentional: Alt+Tab is the app switcher; Ctrl/Cmd+Tab is next tab.
    m.append(
        basic(
            "Ctrl+Shift+Tab = previous tab",
            key="tab",
            mandatory=["command", "shift"],
            to_modifiers=["left_control", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Tab = next tab",
            key="tab",
            mandatory=["command"],
            to_modifiers=["left_control"],
            conditions=unless_passthrough(),
        )
    )

    # --- Word navigation (scoped: never clobber terminal readline / remote)
    m.append(
        basic(
            "Ctrl+Shift+Left = select word left",
            key="left_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_option", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Left = word left",
            key="left_arrow",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Shift+Right = select word right",
            key="right_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_option", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Right = word right",
            key="right_arrow",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Backspace = delete word back",
            key="delete_or_backspace",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Delete = delete word forward",
            key="delete_forward",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )

    # Paragraph navigation (PC Ctrl+Up/Down ≈ macOS Option+Up/Down)
    m.append(
        basic(
            "Ctrl+Shift+Up = select paragraph up",
            key="up_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_option", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Up = paragraph up",
            key="up_arrow",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Shift+Down = select paragraph down",
            key="down_arrow",
            mandatory=["command", "shift"],
            to_modifiers=["left_option", "left_shift"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+Down = paragraph down",
            key="down_arrow",
            mandatory=["command"],
            to_modifiers=["left_option"],
            conditions=unless_passthrough(),
        )
    )

    # --- Home / End family ------------------------------------------------
    for desc, key, mand, to_key, to_mods in [
        (
            "Ctrl+Shift+Home = select to document start",
            "home",
            ["command", "shift"],
            "up_arrow",
            ["left_command", "left_shift"],
        ),
        (
            "Ctrl+Home = document start",
            "home",
            ["command"],
            "up_arrow",
            ["left_command"],
        ),
        (
            "Shift+Home = select to line start",
            "home",
            ["shift"],
            "left_arrow",
            ["left_command", "left_shift"],
        ),
        (
            "Home = line start",
            "home",
            None,
            "left_arrow",
            ["left_command"],
        ),
        (
            "Ctrl+Shift+End = select to document end",
            "end",
            ["command", "shift"],
            "down_arrow",
            ["left_command", "left_shift"],
        ),
        (
            "Ctrl+End = document end",
            "end",
            ["command"],
            "down_arrow",
            ["left_command"],
        ),
        (
            "Shift+End = select to line end",
            "end",
            ["shift"],
            "right_arrow",
            ["left_command", "left_shift"],
        ),
        (
            "End = line end",
            "end",
            None,
            "right_arrow",
            ["left_command"],
        ),
    ]:
        m.append(
            basic(
                desc,
                key=key,
                mandatory=mand,
                to_key=to_key,
                to_modifiers=to_mods,
                conditions=unless_passthrough(),
            )
        )

    # Browser-style tab switching via PageUp/Down (real Ctrl after Ctrl→Cmd)
    m.append(
        basic(
            "Ctrl+PageUp = previous tab",
            key="page_up",
            mandatory=["command"],
            to_modifiers=["left_control"],
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Ctrl+PageDown = next tab",
            key="page_down",
            mandatory=["command"],
            to_modifiers=["left_control"],
            conditions=unless_passthrough(),
        )
    )

    # --- System shortcuts -------------------------------------------------
    m.append(
        basic(
            "Ctrl+Shift+Esc = Activity Monitor",
            key="escape",
            mandatory=["command", "shift"],
            shell_command="open -a 'Activity Monitor'",
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Alt+F4 = quit app",
            key="f4",
            mandatory=["option"],
            to_key="q",
            to_modifiers=["left_command"],
            conditions=unless_remote_vm(),
        )
    )

    # --- Core: Ctrl → Cmd outside terminal / remote / VM ------------------
    m.append(
        basic(
            "Left Ctrl = Cmd",
            key="left_control",
            optional=["any"],
            to_key="left_command",
            conditions=unless_passthrough(),
        )
    )
    m.append(
        basic(
            "Right Ctrl = Cmd",
            key="right_control",
            optional=["any"],
            to_key="right_command",
            conditions=unless_passthrough(),
        )
    )

    # --- Terminal Linux-style copy/paste ----------------------------------
    m.append(
        basic(
            "Terminal: Ctrl+Shift+C = copy",
            key="c",
            mandatory=["control", "shift"],
            to_modifiers=["left_command"],
            conditions=if_terminal(),
        )
    )
    m.append(
        basic(
            "Terminal: Ctrl+Shift+V = paste",
            key="v",
            mandatory=["control", "shift"],
            to_modifiers=["left_command"],
            conditions=if_terminal(),
        )
    )

    # --- Alt+Tab app switcher (Shift reverses; both option sides work) ----
    # Separate rules so Shift is not stripped by an explicit to.modifiers list.
    m.append(
        basic(
            "Alt+Shift+Tab = reverse app switcher",
            key="tab",
            mandatory=["option", "shift"],
            optional=["caps_lock"],
            to_modifiers=["left_command", "left_shift"],
            conditions=unless_remote_vm(),
        )
    )
    m.append(
        basic(
            "Alt+Tab = app switcher",
            key="tab",
            mandatory=["option"],
            optional=["any"],
            to_modifiers=["left_command"],
            conditions=unless_remote_vm(),
        )
    )

    # --- Terminal / remote / VM: Cmd → Ctrl (mirror) ----------------------
    m.append(
        basic(
            "Terminal/remote/VM: Left Cmd → Ctrl",
            key="left_command",
            optional=["any"],
            to_key="left_control",
            conditions=if_passthrough(),
        )
    )
    m.append(
        basic(
            "Terminal/remote/VM: Right Cmd → Ctrl",
            key="right_command",
            optional=["any"],
            to_key="left_control",
            conditions=if_passthrough(),
        )
    )

    return m


def build_rule() -> dict:
    return {
        "description": RULE_DESCRIPTION,
        "manipulators": build_manipulators(),
    }


def is_universal_ctrl_rule(rule: dict) -> bool:
    desc = rule.get("description", "")
    return desc == RULE_DESCRIPTION or desc.startswith("Universal Ctrl")


def upsert_rule(rules: list[dict], rule: dict) -> str:
    """Replace any existing Universal Ctrl rule, or append. Returns action taken."""
    for i, existing in enumerate(rules):
        if is_universal_ctrl_rule(existing):
            rules[i] = deepcopy(rule)
            return "replaced"
    rules.append(deepcopy(rule))
    return "appended"


def export_assets(rule: dict) -> None:
    """Public importable complex-modification asset (no machine state)."""
    ASSETS_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "title": ASSET_TITLE,
        "rules": [rule],
    }
    ASSETS_PATH.write_text(json.dumps(doc, indent=2) + "\n")


def write_public_config(rule: dict) -> None:
    """Portable example karabiner.json for the public repo.

    Intentionally omits:
      - machine_specific (per-machine UUIDs / editor paths)
      - device vendor/product IDs (local hardware)
    """
    config = {
        "profiles": [
            {
                "name": "Default profile",
                "selected": True,
                "complex_modifications": {
                    "rules": [deepcopy(rule)],
                },
                # Empty: do not ship local keyboard product IDs.
                "devices": [],
                # Harmless ANSI default; ISO/JIS users can change in Karabiner UI.
                "virtual_hid_keyboard": {
                    "keyboard_type_v2": "ansi",
                },
            }
        ]
    }
    CONFIG_PATH.write_text(json.dumps(config, indent=2) + "\n")


def merge_into_live_config(live_path: Path, rule: dict) -> str:
    """Merge Universal Ctrl into an existing live karabiner.json.

    Preserves machine_specific, devices, virtual_hid_keyboard, other rules,
    and any other profile fields. Creates a minimal config if the file is missing.
    """
    live_path = live_path.expanduser()
    if live_path.exists():
        config = json.loads(live_path.read_text())
    else:
        config = {
            "profiles": [
                {
                    "name": "Default profile",
                    "selected": True,
                    "complex_modifications": {"rules": []},
                    "devices": [],
                    "virtual_hid_keyboard": {"keyboard_type_v2": "ansi"},
                }
            ]
        }

    profiles = config.setdefault("profiles", [])
    if not profiles:
        profiles.append(
            {
                "name": "Default profile",
                "selected": True,
                "complex_modifications": {"rules": []},
            }
        )

    profile = next((p for p in profiles if p.get("selected")), profiles[0])
    rules = profile.setdefault("complex_modifications", {}).setdefault("rules", [])
    action = upsert_rule(rules, rule)

    live_path.parent.mkdir(parents=True, exist_ok=True)
    live_path.write_text(json.dumps(config, indent=2) + "\n")
    return action


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate Universal Ctrl Karabiner rule / merge into live config"
    )
    parser.add_argument(
        "--merge-into",
        metavar="PATH",
        help=(
            "Merge the generated rule into an existing karabiner.json "
            "(preserves machine_specific, devices, other rules)"
        ),
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Print manipulator descriptions after generating",
    )
    args = parser.parse_args(argv)

    rule = build_rule()
    n = len(rule["manipulators"])

    export_assets(rule)
    write_public_config(rule)
    print(f"Generated {n} manipulators")
    print(f"  → {ASSETS_PATH.relative_to(ROOT)}")
    print(f"  → {CONFIG_PATH.relative_to(ROOT)} (public template, no machine state)")

    if args.merge_into:
        live = Path(args.merge_into)
        action = merge_into_live_config(live, rule)
        print(f"  → {live} ({action} Universal Ctrl rule)")

    if args.list:
        for i, manip in enumerate(rule["manipulators"]):
            print(f"  [{i:02d}] {manip['description']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
