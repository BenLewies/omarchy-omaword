# Voxtype Replacements for Omarchy

An Omarchy desktop-bar plugin for managing Voxtype transcription corrections.
The microphone icon has a swap-arrow badge. Click it or use F10 to open the editor.

## Features

- Search, add, edit, and delete exact phrases or Unicode-aware wildcard replacements.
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
-- F10 opens replacements immediately, without entering a keyboard submap.
hl.unbind("F10")
local voxtypeIgnoreKey = hl.bind("I", function()
  hl.exec_cmd("omarchy-shell bjl.voxtype-replacements-tabs ignore")
end, { description = "Voxtype ignore list (hold F10 + I)", dont_inhibit = true, allow_input_capture = true })
voxtypeIgnoreKey:set_enabled(false)
local voxtypeChordTimeout = hl.timer(function()
  voxtypeIgnoreKey:set_enabled(false)
end, { timeout = 5000, type = "oneshot" })
voxtypeChordTimeout:set_enabled(false)
hl.bind("F10", function()
  voxtypeIgnoreKey:set_enabled(true)
  voxtypeChordTimeout:set_timeout(5000)
  voxtypeChordTimeout:set_enabled(true)
  hl.exec_cmd("omarchy-shell bjl.voxtype-replacements-tabs replacements")
end, { description = "Voxtype replacements", dont_inhibit = true, allow_input_capture = true })
hl.bind("F10", function()
  voxtypeIgnoreKey:set_enabled(false)
  voxtypeChordTimeout:set_enabled(false)
end, { release = true, dont_inhibit = true, allow_input_capture = true })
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

## Wildcard matching

In the editor, click **Matching: Exact** to switch to **Matching: Wildcard**.
Existing rules remain exact unless you explicitly change their mode.
Rows marked `∗` are wildcard rules; `=` marks exact rules.

- `*` matches zero or more Unicode word characters (letters, numbers, underscore).
- `?` matches exactly one such character.
- Matching ignores capitalization and respects word boundaries.
- Wildcards never consume spaces or punctuation. Literal spaces in a pattern match spaces.
- A pattern must contain at least one letter or number; bare `*` is rejected.
- Other regex characters are literal. Use Exact mode for literal `*` or `?` characters.

Examples: `Якуб*` matches `Якубэс` and `Якубюс`; `Jakub?s` matches `Jakubes` and `Jakubas`.
For overlapping wildcard rules at the same position, the pattern with more literal
characters wins (ties use alphabetical order). Replacement text is inserted literally
in a single pass, so wildcard rules do not repeatedly transform one another's output.

Voxtype's built-in exact replacements run first. Wildcards run afterward through
`output.post_process.command`. An existing post-processing command is preserved and
runs before wildcard matching. Profiles that override `post_process_command` bypass
the global hook and therefore bypass these wildcard rules.

Wildcard rules are stored locally in `~/.config/voxtype/wildcard-replacements.json`
(or the equivalent under `$XDG_CONFIG_HOME`). They are not committed to this repository.
The first wildcard save connects the hook automatically. Deleting the last wildcard and ignore entry
restores the previous command. Both config and rule files are backed up before edits.
Before uninstalling this plugin, delete all wildcard rules and ignore entries so its hook is disconnected.

## Development

- `Editor.qml`: bar icon, popup, shortcuts, and forms.
- `backend.py`: JSON interface, TOML/JSON edits, backups, validation, and service restart.
- `postprocess.py`: stdin/stdout wildcard matcher and existing-hook integration.
- `vendor/`: bundled TOMLKit dependency and license.

Run the config-preservation and edit-validation tests without modifying your actual config:

```bash
python3 -B -m unittest discover -s tests -v
```

## Ignore list

Open **Ignore list** in the F10 popup to add, edit, search, or delete ignored words
or phrases. Save & apply uses the same backups, conflict detection, and busy
checks as replacements. Matching is literal, case-insensitive, and respects word
boundaries; `*` and `?` are literal characters here. Ignored phrases are removed
after replacements, and deletion gaps and adjacent punctuation are tidied.

To initialize the conservative defaults once (existing ignore lists, including
an intentionally empty list, are preserved):

```bash
cd ~/.config/omarchy/plugins/bjl.voxtype-replacements
python3 -B -c 'import backend; print(backend.mutate({"action": "seed_ignore", "revision": backend.snapshot()["revision"]})["message"])'
```

The initial list is `um`, `umm`, `uh`, `uhh`, `erm`, and `ermm`. Words such as
“like”, “so”, and “well” are retained because they can carry meaning. Deleting
all entries keeps the list empty; defaults are never silently re-added.

The ignore list is stored in the `ignore` array of `wildcard-replacements.json`.
The post-processing hook stays connected while either wildcard rules or ignore
entries exist. Before uninstalling, delete both kinds of entries to restore the
previous command. A profile overriding the global hook bypasses both features.

Keyboard shortcuts: tap F10 to open Replacements. Hold F10 and press I to open
the Ignore list. The bar tooltip shows both shortcuts.

The bar icon always opens Replacements, including when Ignore list was last
selected. F10 uses the normal keymap throughout; its temporary I binding is
disabled on F10 release and has a five-second fallback timeout.
