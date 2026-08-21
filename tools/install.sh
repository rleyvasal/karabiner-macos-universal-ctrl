#!/usr/bin/env bash
# Install Universal Ctrl into a live Karabiner-Elements config.
#
# Usage:
#   ./tools/install.sh              # default: copy importable asset only
#   ./tools/install.sh --merge      # merge rule into ~/.config/karabiner/karabiner.json
#   ./tools/install.sh --full-config  # install portable template (preserves machine_specific)
#   ./tools/install.sh --help
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${KARABINER_CONFIG_DIR:-$HOME/.config/karabiner}"
ASSET_SRC="$ROOT/assets/complex_modifications/universal_ctrl.json"
ASSET_DEST="$DEST/assets/complex_modifications/universal_ctrl.json"
LIVE_CONFIG="$DEST/karabiner.json"
GENERATE=(python3 "$ROOT/tools/generate_universal_ctrl.py")

MODE="asset"
RELOAD=0

usage() {
  cat <<'EOF'
Install Universal Ctrl — PC-style Ctrl layout for macOS.

Ctrl acts like Command in normal apps. Terminals, remotes, and VMs keep
real Control. Colemak-DH lives in a separate repo and is not installed
here: https://github.com/rleyvasal/karabiner-macos-colemak-dh

Modes:
  (default)       Copy the complex-modification asset only. Safest for public
                  clones and machines that already have a Karabiner setup.
                  Enable in UI: Complex Modifications → Add rule →
                  "Universal Ctrl — PC-style layout for macOS"

  --merge         Merge/replace only the Universal Ctrl rule into the live
                  karabiner.json. Preserves machine_specific, devices,
                  virtual_hid_keyboard, and any other rules.

  --full-config   Write the portable public template as karabiner.json.
                  If a live config already exists, its machine_specific block
                  is preserved. Device IDs from the repo are not shipped
                  (template uses empty devices[]). Prefer --merge on machines
                  that already have custom profile settings.

  --reload        After install, kickstart karabiner_console_user_server
                  (macOS) so the config reloads without a full logout.

Environment:
  KARABINER_CONFIG_DIR   Override config dir (default: ~/.config/karabiner)

Examples:
  ./tools/install.sh
  ./tools/install.sh --merge --reload
  KARABINER_CONFIG_DIR=/tmp/ke-test ./tools/install.sh --merge
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --merge) MODE="merge"; shift ;;
    --full-config) MODE="full"; shift ;;
    --asset) MODE="asset"; shift ;;
    --reload) RELOAD=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

mkdir -p "$DEST/assets/complex_modifications"

case "$MODE" in
  asset)
    echo "Regenerating public rule …"
    "${GENERATE[@]}"
    cp "$ASSET_SRC" "$ASSET_DEST"
    cat <<EOF

Installed asset only (recommended for public clone / shared machines):

  $ASSET_DEST

Enable it in Karabiner-Elements:

  Complex Modifications → Add rule
  → "Universal Ctrl — PC-style layout for macOS"

This does not modify $LIVE_CONFIG
(machine_specific, devices, and other rules are untouched).

For a no-UI update of an existing profile, re-run:

  ./tools/install.sh --merge
EOF
    ;;

  merge)
    if [[ -f "$LIVE_CONFIG" ]]; then
      TS="$(date +%Y%m%d-%H%M%S)"
      BACKUP="$LIVE_CONFIG.bak-pre-universal-ctrl-$TS"
      cp -p "$LIVE_CONFIG" "$BACKUP"
      echo "Backup: $BACKUP"
    else
      echo "No existing config at $LIVE_CONFIG — will create a minimal one."
      mkdir -p "$DEST"
    fi

    echo "Regenerating public rule and merging into live config …"
    "${GENERATE[@]}" --merge-into "$LIVE_CONFIG"
    cp "$ASSET_SRC" "$ASSET_DEST"
    cat <<EOF

Merged Universal Ctrl into:

  $LIVE_CONFIG

Preserved (if present): machine_specific, devices, virtual_hid_keyboard,
other complex_modification rules. Also refreshed:

  $ASSET_DEST
EOF
    ;;

  full)
    echo "Regenerating public rule …"
    "${GENERATE[@]}"

    if [[ -f "$LIVE_CONFIG" ]]; then
      TS="$(date +%Y%m%d-%H%M%S)"
      BACKUP="$LIVE_CONFIG.bak-pre-universal-ctrl-$TS"
      cp -p "$LIVE_CONFIG" "$BACKUP"
      echo "Backup: $BACKUP"

      python3 - <<PY
import json
from pathlib import Path

src = json.loads(Path(r"$ROOT/karabiner.json").read_text())
dst_path = Path(r"$LIVE_CONFIG")
dst = json.loads(dst_path.read_text())

if "machine_specific" in dst:
    src["machine_specific"] = dst["machine_specific"]

src_profile = src["profiles"][0]
dst_profile = next(
    (p for p in dst.get("profiles", []) if p.get("selected")),
    (dst.get("profiles") or [None])[0],
)
if dst_profile:
    if dst_profile.get("devices"):
        src_profile["devices"] = dst_profile["devices"]
    if dst_profile.get("virtual_hid_keyboard"):
        src_profile["virtual_hid_keyboard"] = dst_profile["virtual_hid_keyboard"]
    for key, value in dst_profile.items():
        if key not in src_profile:
            src_profile[key] = value

dst_path.write_text(json.dumps(src, indent=2) + "\n")
print("Wrote portable template → $LIVE_CONFIG")
print("(preserved live machine_specific and local devices when present)")
PY
    else
      mkdir -p "$DEST"
      cp "$ROOT/karabiner.json" "$LIVE_CONFIG"
      echo "Wrote portable template → $LIVE_CONFIG"
    fi
    cp "$ASSET_SRC" "$ASSET_DEST"
    echo "Also installed asset → $ASSET_DEST"
    echo
    echo "Note: --full-config replaces profile rules with the public template."
    echo "Prefer --merge if you already customize complex_modifications."
    ;;
esac

if [[ "$RELOAD" -eq 1 ]]; then
  if [[ "$(uname -s)" == "Darwin" ]]; then
    uid="$(id -u)"
    svc="gui/${uid}/org.pqrs.service.agent.karabiner_console_user_server"
    if launchctl print "$svc" >/dev/null 2>&1; then
      echo "Reloading Karabiner ($svc) …"
      launchctl kickstart -k "$svc" || true
    else
      echo "Karabiner launchd service not found; open Karabiner-Elements or log out/in."
    fi
  else
    echo "--reload is only implemented on macOS."
  fi
fi

echo "Done."
