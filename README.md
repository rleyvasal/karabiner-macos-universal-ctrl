# macOS Unified Cmd/Ctrl

Unify Ctrl and Cmd modifiers on macOS - use one key for all shortcuts.

## Why?

When switching between Windows, Linux, and macOS, keyboard shortcuts are inconsistent. This project allows you to use **Ctrl for everything** on macOS, matching the behavior of other operating systems. No more context-switching between Cmd and Ctrl depending on which OS is being used.

On macOS, Cmd is used for system shortcuts (copy/paste) and Ctrl for Unix/terminal shortcuts (interrupt). With this solution, Ctrl handles both.

## Installation (Hammerspoon)

1. Install Hammerspoon:
   `brew install --cask hammerspoon`

2. Grant Accessibility permissions:
   - System Settings → Privacy & Security → Accessibility
   - Enable Hammerspoon

3. Copy `init.lua` to `~/.hammerspoon/init.lua`

4. Reload Hammerspoon config

## Known Limitations

**Browser Password Fields**: Due to browser security restrictions, Ctrl shortcuts may not work in password input fields. Use Cmd (⌘) directly in these fields, or mouse paste functionality.

## Adding Exceptions

Edit the `exceptions` table in `init.lua` to add Ctrl shortcuts that should NOT become Cmd.
