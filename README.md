# Voxtype Replacements

**Fix recurring dictation mistakes from your Omarchy bar.**

When voice typing keeps getting a name, product, or technical term wrong, save the
correction once. Add exact phrases or wildcard rules without editing TOML by hand.
Works with Voxtype's Parakeet and Whisper engines through its text-processing pipeline.

![Voxtype Replacements popup showing sample exact and wildcard rules](preview.png)

## Why use it?

- Correct names and technical terms from a searchable bar popup.
- Group spelling variants with Unicode-aware wildcards: `kuber*` → `Kubernetes`.
- Stay on the keyboard: optional F10, Ctrl+N, Tab, and Enter to save.
- Keep your config comments and unrelated settings. Saves create backups.
- Work locally: no account, API key, telemetry, or model retraining required by this plugin.

This is a correction editor for **Voxtype**, not a transcription engine. It does
not improve acoustic recognition; it corrects the text Voxtype produces.

## Requirements

- Omarchy **4.0.4** with its Quickshell `qs.Ui` API (tested); older shell versions are unverified.
- A working **Voxtype** setup and user `voxtype.service` (tested with Voxtype **1.1.0**, Parakeet).
- Python **3.11+** and systemd user services. TOMLKit is bundled; no pip install needed.

Whisper uses the same Voxtype output pipeline but has not had a separate live
speech test for this release. This plugin does not install or configure Voxtype itself.

## Install

Once the repository is public:

```bash
omarchy plugin add https://github.com/BenLewies/omarchy-voxtype-replacements --enable
```

Click the microphone/swap icon in the right side of the bar. No config is changed
until you explicitly save a rule. If you already have a private development copy,
authenticate with GitHub before fetching updates.

### Optional F10 shortcut

Check `omarchy menu keybindings --print` first. If F10 is unused, add this to
`~/.config/hypr/bindings.lua`:

```lua
o.bind("F10", "Voxtype replacements", "omarchy-shell shell toggle bjl.voxtype-replacements")
```

Run `hyprctl reload`, then `hyprctl configerrors`. If F10 is already bound, choose a
free shortcut or explicitly unbind the old action first. Installation does not
change your keyboard shortcuts automatically.

## Your first correction

1. Open the popup. The **Misheard phrase** field receives focus.
2. Enter `oh marky`, Tab to **Replace with**, and enter `Omarchy`.
3. Click **Save & apply**, or press Enter in the replacement field.

A successful save clears the form and focuses the next correction. Select a row to
edit it. **New (+)** / **Ctrl+N** clears the form; **+** works outside text fields or
from an empty search. **Escape** closes the popup. Delete requires a second click.

Save while Voxtype is idle. The plugin restarts the active user service to apply
changes; if dictation is in progress, it asks you to finish before saving.

## Exact or wildcard?

Click **Matching: Exact** to toggle the mode. Existing rules stay exact unless
explicitly changed. `=` marks an exact rule; `∗` marks a wildcard rule.

| Mode | Misheard phrase | Replacement | Matches |
| --- | --- | --- | --- |
| Exact | `oh marky` | `Omarchy` | That phrase, ignoring case |
| Wildcard | `kuber*` | `Kubernetes` | Words beginning with `kuber` |
| Wildcard | `Jakub?s` | `Jacobus` | `Jakubes`, `Jakubas`, `Jakubus` |
| Wildcard | `Якуб*` | `Jacobus` | Cyrillic variants such as `Якубэс` |

`*` matches zero or more Unicode word characters; `?` matches one. Word characters
include letters, numbers, and underscores. Wildcards do not consume whitespace or
punctuation. Other regex symbols are literal, and a pattern must include a letter
or number. Use Exact mode for literal `*` or `?`.

More literal characters take priority when wildcard patterns overlap at the same
position; alphabetical order breaks ties. Replacements happen in one pass.
Exact rules run first through Voxtype, then the plugin's wildcard hook runs.
An existing post-processing command is preserved and runs before wildcards.

## Privacy, backups, and limitations

Rules live in `$XDG_CONFIG_HOME/voxtype/` (normally `~/.config/voxtype/`):

- `config.toml`: Voxtype settings and exact replacements.
- `wildcard-replacements.json`: wildcard rules and the previous hook command.
- Timestamped `.bak.*` files: previous versions, created before saves.

Personal rules are never included in the repository. The plugin makes no network
requests; a pre-existing user-supplied hook can have its own network behavior.
See [SECURITY.md](SECURITY.md) for the actual access and failure boundaries.

Known limits:

- Single-line replacement editor; multiline entry is not yet supported.
- Profiles with their own post-processing command bypass the global wildcard hook.
- Unsaved form text is cleared when reopening or reloading the popup.
- Backups accumulate; archive/delete older copies when you no longer need them.
- Use the standard Voxtype config path; a daemon started with a separate `--config`
  file needs that file edited separately.

## Troubleshooting

- **Busy:** finish dictation and wait for Voxtype to become idle, then save again.
- **Config changed elsewhere:** click Reload, select the rule again, and save.
- **Missing config:** complete Voxtype setup first.
- **Saved but not applied:** run `systemctl --user restart voxtype` when idle.
- **Wildcards disconnected:** save a wildcard rule to reconnect the hook.
- **Old popup after an update:** run `omarchy restart shell` to clear cached QML.

Report reproducible bugs at [GitHub Issues](https://github.com/BenLewies/omarchy-voxtype-replacements/issues)
using invented sample phrases, plugin/Omarchy/Voxtype versions, and the error text.

## Uninstall safely

First stop dictating, then disconnect the wildcard hook **before** removing the plugin:

```bash
python3 -B "${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/plugins/bjl.voxtype-replacements/backend.py" disconnect
```

Continue only if it prints `"ok": true`. This restores the previous post-processing
command, restarts Voxtype when active and idle, and retains saved wildcard rules.
If it reports a restart failure, restart Voxtype successfully before removal.

```bash
omarchy plugin remove bjl.voxtype-replacements
```

Remove the optional F10 line from `~/.config/hypr/bindings.lua` and reload Hyprland.
Exact rules remain active in Voxtype; wildcard rules remain saved but disconnected.
Backups and user rules are deliberately retained.

## Development and license

```bash
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
omarchy plugin validate .
```

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

TOMLKit **0.15.2** is bundled under its own [MIT license](vendor/tomlkit-0.15.2.dist-info/licenses/LICENSE).
