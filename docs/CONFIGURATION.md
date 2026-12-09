# Configuration, removal and migration

[← Back to OmaWord](../README.md)

## Configuration and safeguards

OmaWord uses `~/.config/voxtype/config.toml` and `~/.config/voxtype/wildcard-replacements.json`, respecting `XDG_CONFIG_HOME`. The existing filenames are retained for compatibility. User phrases and configuration backups are never included in the repository.

Recording settings update `audio.max_duration_secs`; if Voxtype is stopped, the limit takes effect when it starts. Saving backs up changed files, preserves unrelated TOML settings and comments, and restarts an active, idle Voxtype service. Finish recording before applying a change. If another program edits the files, reload before saving again. Reopening retains unsaved form edits; reloading asks before discarding them.

An existing post-processing command is preserved and runs before OmaWord's wildcard, ignore, emoji, and punctuation processing. Profiles that override the global post-processing command bypass these features. Native Voxtype replacements continue to follow Voxtype's own configuration.

## Remove

Disconnect OmaWord's hook **before** removing its files. This restores the previous post-processing command and keeps your personal rules for a future reinstall. The command applies the normal backup, conflict, and busy checks:

```bash
cd ~/.config/omarchy/plugins/bjl.omaword
python3 -B -c 'import backend; print(backend.mutate({"action": "disconnect", "revision": backend.snapshot()["revision"]})["message"])'
```

If it reports an error, resolve it before continuing. Remove any OmaWord keyboard shortcut in Omaplug or your Hyprland configuration, then:

```bash
omarchy plugin remove bjl.omaword
```

Exact replacements already stored in Voxtype remain active. To remove those too, delete the unwanted phrases in OmaWord before disconnecting. Rule files and timestamped backups are intentionally retained.

## Upgrading from Voxtype Replacements

OmaWord is the new name of `omarchy-voxtype-replacements`. The plugin ID is now `bjl.omaword`. Do not run both plugins together.

Back up your Voxtype configuration before migrating. Update the plugin directory, bar entry, shortcuts, and the absolute `postprocess.py` path in Voxtype's post-processing command to the new installation. Keep `wildcard-replacements.json` and its `previous_command` intact. Restart Voxtype only while idle. The new version reads the same rule files; there is no need to recreate your phrases or collections.


## Keyboard shortcuts

In the phrase and ignore tabs, **Ctrl+N** starts a new phrase, **Ctrl+S** saves it, **Ctrl+F** focuses search (also available in Collections), and **Escape** closes the popup. Phrase shortcuts and search are disabled in Settings. Unfinished edits are retained when you close the popup; switching tabs, selecting another phrase, starting a new phrase, or reloading asks before discarding them. **+** also starts a phrase outside text fields or in an empty search field.

Use Omaplug's **Keyboard shortcut** action to assign a shortcut to the popup. OmaWord’s optional **Set up recommended shortcuts** action installs available bindings after confirmation, preserving existing assignments. Use `python3 -B setup_shortcuts.py --check` from the plugin directory to preview availability without changes, or `--remove` to remove its managed bindings. This setup supports Omarchy’s Lua configuration. Existing personal bindings remain yours to manage. Existing users can update their F10 commands to:

```bash
omarchy-shell bjl.omaword-tabs replacements  # Phrases
omarchy-shell bjl.omaword-tabs ignore        # Ignore list
omarchy-shell bjl.omaword-tabs collections   # Collections
omarchy-shell bjl.omaword-tabs settings      # Settings
```


## Number formatting details

The `number_formatting` switch is stored in `wildcard-replacements.json`; existing replacement and emoji settings are preserved. It does not enable punctuation inference or sentence rewriting.

Formatting refinements from continuous dictation:

- Attached AM/PM is supported: `9am` becomes `09:00` and `9pm` becomes `21:00`.
- Split decade + unit years are joined after a full named-month date when
  punctuation or the end of input closes the date: `26 December 2020 6,` becomes
  `26 December 2026,`. Unrelated digit sequences and following times are not joined.
- Missing sentence spaces before common sentence starters are repaired, such as
  `goes.Then` and `appointment.On`. This does not infer additional punctuation.
- Mixed digits and words are supported in scaled numbers and decimals:
  `1 thousand 1 hundred and 11` becomes `1111`;
  `1 million 2 hundred and 50 5 thousand 3 hundred and 90 2 point 6 5`
  becomes `1255392.65`. Adjacent bare digits outside these constructions remain
  separate to avoid changing identifiers or unrelated numbers.
