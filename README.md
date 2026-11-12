# OmaWord

**Your words. Your rules.**

Custom phrases, cleaner dictation, and emoji by voice — a Voxtype toolkit for the Omarchy desktop bar.

![OmaWord phrases with the Match column and settings gear](docs/screenshots/phrases.png)

OmaWord turns the words you say into the text you want. Fix recurring transcription mistakes, expand a short phrase into longer text, remove unwanted filler words, and speak your favourite emoji. Everything is managed from one small, theme-aware popup.

| You say | OmaWord produces | Set up |
| --- | --- | --- |
| `omar key` | `Omarchy` | Add a personal phrase |
| `my sign off` | `Kind regards, Ben` | Add a personal phrase |
| `um, let's begin` | `let's begin` | Add `um` to Ignore list |
| `thumbs up emoji` | 👍 | Apply the Top 100 emojis collection |

## Make dictation your own

- **Personal phrases:** search, add, edit, or delete exact matches and Unicode-aware wildcard rules.
- **Visible matching modes:** the Match column shows **Match Exactly** or **Match Pattern** beside every phrase.
- **Recording settings:** use the gear tab to set the recording limit from 5 to 3600 seconds.
- **Recording countdown:** remaining time appears above the Voxtype overlay while recording, with an audio-reactive fill when `voxtype-audio-bridge` is available.
- **Cleaner text:** remove chosen filler words and tidy redundant punctuation, including punctuation after emoji.
- **Spoken emoji:** 100 popular emoji with full names and short aliases, bundled locally. Personal emoji phrases take priority.
- **Collections:** switch bundled phrase collections on or off without changing your own rules.
- **Built for the bar:** native Omarchy styling, keyboard navigation, and a microphone-and-sparkle icon.
- **Careful saves:** timestamped backups, configuration conflict checks, and refusal to apply changes while Voxtype is busy.

OmaWord's rule processing runs locally and makes no network requests. Speech recognition is provided by your existing Voxtype installation; its engine and privacy settings remain your choice. OmaWord is an independent community plugin.

## Requirements

- Omarchy Quattro / 4.x with the Quickshell `qs.Ui` plugin API.
- A configured Voxtype installation supporting `[text.replacements]` and `output.post_process.command`.
- A user `voxtype.service`, Python 3.11 or newer, and systemd user services.
- Voxtype’s `config set audio.max_duration_secs` command for changing the recording limit. The countdown follows the Voxtype state file and overlay; its audio-reactive fill additionally uses `voxtype-audio-bridge`.
- An emoji-capable font for emoji rendering.

TOMLKit 0.15.2 is bundled. No pip installation, account, or additional online service is required by OmaWord.

## Install

```bash
omarchy plugin add https://github.com/BenLewies/omarchy-omaword.git --enable
```

Alternatively, paste that repository URL into **Omaplug → Install**. Marketplace discovery requires an approved listing; installing by repository URL works once the repository is public.

Click the **OmaWord** microphone-and-sparkle icon in the bar. If it is not visible, use Omarchy's bar settings to place `bjl.omaword` in the right section.

## First use

1. In **Phrases**, enter the spoken phrase and the text to insert. Choose **Exact match** or click it to switch to **Pattern ∗**, then click **Save & apply**.
2. In **Ignore list**, add fillers you want removed, such as `um` or `uh`.
3. In **Collections**, click **Activate** to connect the bundled emoji collection on a fresh installation. Individual switches also apply immediately.
4. Expand **Explore all phrases** or search for an emoji to see its spoken names and aliases.
5. Dictate with Voxtype as usual. Say **thumbs up emoji**, **heart emoji**, or **laugh emoji**.

### Exact phrases and patterns

The **Match** column sits between **When I Say** and **Write This**:

| Match | Behaviour |
| --- | --- |
| **Match Exactly** | Matches the phrase literally; `?` and `*` are not wildcards. |
| **Match Pattern** | `?` matches one letter or number; `*` matches zero or more within a word. |

For example, save `cr??? scan` → `Crediscan` in **Pattern ∗** mode. Dictating “one two three crazy scan” then produces “one two three Crediscan”. Typing question marks into an exact phrase does not enable pattern matching automatically.

Matching ignores capitalisation. Exact phrase behaviour is provided by Voxtype; wildcard and ignore matching respect word boundaries. Wildcards stay within words. See the [rule reference](docs/RULES.md) for matching, aliases, precedence, and collection details.

The emoji collection is selected by default, but simply opening OmaWord does not modify your configuration. A save, collection toggle, or **Activate** connects its processing hook.

## Keyboard shortcuts

In the phrase and ignore tabs, **Ctrl+N** starts a new phrase, **Ctrl+S** saves it, **Ctrl+F** focuses search (also available in Collections), and **Escape** closes the popup. Phrase shortcuts and search are disabled in Settings. Unfinished edits are retained when you close the popup; switching tabs, selecting another phrase, starting a new phrase, or reloading asks before discarding them. **+** also starts a phrase outside text fields or in an empty search field.

Use Omaplug's **Keyboard shortcut** action to assign a shortcut to the popup. OmaWord does not take over F10 automatically. Existing users can update their F10 commands to:

```bash
omarchy-shell bjl.omaword-tabs replacements  # Phrases
omarchy-shell bjl.omaword-tabs ignore        # Ignore list
omarchy-shell bjl.omaword-tabs collections   # Collections
omarchy-shell bjl.omaword-tabs settings      # Settings
```

## Recording settings

Open OmaWord and click the **gear icon** to open Settings:

1. Enter a **Recording limit (seconds)** between **5 and 3600** (one hour). For example, **60** is one minute and **300** is five minutes.
2. Finish any recording or transcription, then click **Apply** while dictation is idle.
3. Check the confirmation message before starting your next recording.

This changes Voxtype's `audio.max_duration_secs` setting. OmaWord backs up the configuration and restarts an active Voxtype service after saving; if the service is stopped, the limit applies when it starts. If the limit changes elsewhere while you are editing, OmaWord asks you to retry using the refreshed value.

![Settings tab with a five-minute recording limit](docs/screenshots/settings.png)

### Recording limit countdown

While you dictate, OmaWord displays the time remaining as **minutes:seconds** above the Voxtype recording overlay. With a 300-second limit, the timer begins at **5:00**; the screenshot below shows **4:56** remaining.

![Recording countdown showing 4:56 remaining above the Voxtype waveform](docs/screenshots/recording-countdown.png)

The countdown appears automatically when Voxtype is recording and its overlay is visible. You can close OmaWord's popup and keep dictating. The timer follows the overlay on its monitor and disappears when recording ends. The bar icon also highlights during the final **10 seconds**, and its tooltip reports the remaining time.

The digits contain an audio-reactive fill driven by `voxtype-audio-bridge`, with a faint outlined time display that remains legible during pauses. The waveform and level meter beneath the digits belong to Voxtype's recording overlay. If the audio bridge is unavailable, the countdown still displays the remaining time without the audio animation.

OmaWord estimates remaining time from the configured recording limit and Voxtype's recording-state timestamp. Voxtype enforces the recording limit; the countdown is a visual guide. If the timer does not appear, check that the OmaWord bar plugin is enabled and that Voxtype's recording overlay is visible. The audio-reactive fill also requires `voxtype-audio-bridge` on your PATH.

## Collections

Browse and search the bundled spoken emoji collection, then enable it with its switch. Expand the collection to see the available phrases.

![Spoken emoji collection and example phrases](docs/screenshots/collections.png)

## Configuration and safeguards

OmaWord uses `~/.config/voxtype/config.toml` and `~/.config/voxtype/wildcard-replacements.json`, respecting `XDG_CONFIG_HOME`. The existing filenames are retained for compatibility. User phrases and configuration backups are never included in the repository.

Saving backs up changed files, preserves unrelated TOML settings and comments, and restarts an active, idle Voxtype service. Finish recording before applying a change. If another program edits the files, reload before saving again. Reopening retains unsaved form edits; reloading asks before discarding them.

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

## Development

```bash
python3 -B -m unittest discover -s tests -v
```

Tests use temporary configuration files and mocked service calls. They cover configuration preservation, conflicting edits, exact and wildcard rules, ignore lists, emoji collections, punctuation cleanup, and hook disconnection.

## License and credits

**MIT License — Copyright (c) 2026 Ben Lewies.** See [LICENSE](LICENSE).

Bundled TOMLKit retains its [MIT license](vendor/tomlkit-0.15.2.dist-info/licenses/LICENSE). Unicode emoji data retains the [Unicode license](UNICODE-LICENSE.txt). These third-party notices remain intact. The emoji collection uses Unicode's 2021 frequency ranking and Emoji 17.0 names; see the rule reference for sources.
