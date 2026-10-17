# Voxtype Replacements for Omarchy

An Omarchy desktop-bar plugin for managing Voxtype transcription corrections.
The microphone icon has a swap-arrow badge. Click it or use F10 to open the editor.

## Features

- Search, add, edit, and delete phrase replacements.
- Case-insensitive duplicate detection and confirmation before deletion.
- **New (+)** starts a correction and focuses the misheard-phrase field.
- **+** works outside text fields or from an empty search; **Ctrl+N** works throughout the popup.
- **Save & apply** backs up the config and restarts an active, idle Voxtype service.
- Refuses edits while Voxtype reports recording/transcribing, and detects stale configuration.
- Preserves unrelated TOML settings and comments; writes the config atomically.

## Requirements

- Omarchy's Quickshell desktop shell with the `qs.Ui` plugin API.
- Voxtype with `[text.replacements]` support and a user `voxtype.service`.
- Python 3.11+ and systemd user services.

TOMLKit 0.15.2 is bundled under `vendor/`, including its MIT license. No pip installation is required.

## Install

Clone this repository into `~/.config/omarchy/plugins/bjl.voxtype-replacements`.
Since the repository is private, authenticate to GitHub first.

```bash
gh repo clone BenLewies/omarchy-voxtype-replacements ~/.config/omarchy/plugins/bjl.voxtype-replacements
omarchy-shell shell rescanPlugins
omarchy plugin enable bjl.voxtype-replacements
```

If discovery has not finished, repeat the enable command after a moment.
The widget is placed in the right section of the bar.

Add the following to `~/.config/hypr/bindings.lua` after checking that F10 is available:

```lua
o.bind("F10", "Voxtype replacements", "omarchy-shell shell toggle bjl.voxtype-replacements")
```

Then run `hyprctl reload` and `hyprctl configerrors`.
If edited QML remains cached, run `omarchy restart shell`.

## Usage and data

Enter a misheard phrase such as `omar key` and its replacement `Omarchy`, then click **Save & apply**.
Select an existing row to edit it. Use **New (+)** to clear the form for another rule.
Deleting a rule requires clicking **Delete**, then **Confirm delete**.

The plugin reads `$XDG_CONFIG_HOME/voxtype/config.toml`, defaulting to
`~/.config/voxtype/config.toml`. Each save creates a timestamped
`config.toml.bak.*` alongside it. User rules and backups are not part of this repository.
If another program edits the config, click **Reload** before saving again.
Reloading or reopening the popup clears unsaved form changes.

The plugin checks that Voxtype is idle before restarting it. Avoid beginning a new
recording during a save. If restart fails, the saved changes remain on disk and
the editor shows a manual restart command.

## Development

- `Editor.qml`: bar icon, popup, shortcuts, and forms.
- `backend.py`: JSON interface, TOML edits, backups, validation, and service restart.
- `vendor/`: bundled TOMLKit dependency and license.

Run the config-preservation and edit-validation tests without modifying your actual config:

```bash
python3 -B -m unittest discover -s tests -v
```
