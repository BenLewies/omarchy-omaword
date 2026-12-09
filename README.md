# OmaWord

**Your words. Your rules.**

Say it your way. Get the text you want. Personalise Voxtype dictation from your Omarchy bar.

![OmaWord phrases with the Match column and settings gear](docs/screenshots/phrases.png)

Less correcting. More expressing. OmaWord fixes familiar mishearings, skips the fillers, and adds emoji by voice.

| You say | OmaWord produces | Set up |
| --- | --- | --- |
| `omar key` | `Omarchy` | Add a personal phrase |
| `my sign off` | `Kind regards, Ben` | Add a personal phrase |
| `um, let's begin` | `let's begin` | Add `um` to Ignore list |
| `thumbs up emoji` | 👍 | Apply the Top 100 emojis collection |

## Make dictation your own

- **Get names right.** Turn recurring mishearings into the words you meant.
- **Say less, write more.** Expand short phrases into signatures and reusable text.
- **Skip the fillers.** Remove “um” and “uh”, and clean up stray punctuation.
- **Speak in emoji.** Say “thumbs up emoji” and get 👍. Choose from 100 favourites.
- **Set your pace.** Choose a recording limit from 5 seconds to one hour.
- **See your time.** Watch the countdown animate to your voice, with a bar highlight for the final 10 seconds.
- **Feel at home.** A compact popup that follows your Omarchy theme, with keyboard shortcuts and automatic backups.

Phrase processing stays local. No extra account or online service required. Speech recognition uses your existing Voxtype setup. OmaWord is an independent community plugin.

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

Catch one phrase or several variations. The **Match** column makes each rule clear:

| Match | Behaviour |
| --- | --- |
| **Match Exactly** | Matches the phrase literally; `?` and `*` are not wildcards. |
| **Match Pattern** | `?` matches one letter or number; `*` matches zero or more within a word. |

Choose **Pattern ∗** for `cr??? scan` → `Crediscan`: “one two three crazy scan” becomes “one two three Crediscan”. Wildcards only work in Pattern mode.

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

**A quick thought or a longer take — choose your limit.** Open the **gear tab**, enter **5–3600 seconds**, and click **Apply** while dictation is idle. Set **300** for five minutes. Changes are backed up and applied to Voxtype automatically.

![Settings tab with a five-minute recording limit](docs/screenshots/settings.png)

### Follow your voice from recording to text

The floating **Listening** overlay combines a voice-reactive waveform with your
**minutes:seconds** countdown. It switches to **Transcribing** when you stop,
then fades away when processing finishes. Colours follow the selected Omarchy
theme, and decorative motion respects the desktop animation setting. The bar
still highlights the final **10 seconds** of recording.

![Listening overlay with a voice-reactive waveform and 4:59 remaining](docs/screenshots/dictation-overlay.png)

Voice levels come from `voxtype-audio-bridge`, using Voxtype's existing audio
socket. The countdown works without the bridge. Remaining time is an estimate;
Voxtype controls the recording limit. The overlay does not take keyboard focus
or intercept clicks, and it stays on the screen where recording started.

To replace Voxtype's original waveform, apply this once while dictation is idle:

```bash
voxtype config set osd.enabled false
systemctl --user restart voxtype.service
omarchy restart shell
```

Keep OmaWord enabled in the bar. If the old code remains after an update,
`omarchy restart shell` loads the new overlay. To restore Voxtype's original
waveform, set `osd.enabled` back to `true` and restart `voxtype.service` while idle.
For troubleshooting, `omarchy-shell bjl.omaword.overlay status` reports the
recording state, countdown, target screen, visibility, and audio level.

## Collections

**Add a little personality.** Enable the Top 100 emojis collection, find a favourite, and say its name. “Heart emoji” becomes ❤️.

![Spoken emoji collection and example phrases](docs/screenshots/collections.png)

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

## Development

```bash
python3 -B -m unittest discover -s tests -v
```

Tests use temporary configuration files and mocked service calls. They cover configuration preservation, conflicting edits, exact and wildcard rules, ignore lists, emoji collections, punctuation cleanup, and hook disconnection.

## License and credits

**MIT License — Copyright (c) 2026 Ben Lewies.** See [LICENSE](LICENSE).

Bundled TOMLKit retains its [MIT license](vendor/tomlkit-0.15.2.dist-info/licenses/LICENSE). Unicode emoji data retains the [Unicode license](UNICODE-LICENSE.txt). These third-party notices remain intact. The emoji collection uses Unicode's 2021 frequency ranking and Emoji 17.0 names; see the rule reference for sources.


## Local number, date and time formatting

Open the gear tab and switch **Numbers, dates and times** on or off. This uses
English rules in the existing dictation hook, with no downloads, network calls,
background worker or language model required at runtime.

Examples:

| Spoken text | Written text |
| --- | --- |
| the sixteenth | the 16th |
| sixteenth of December twenty twenty six | 16 December 2026 |
| half past two in the afternoon | 14:30 |
| at two thirty | at 2:30 |
| fourteen thirty | 14:30 |
| twenty five percent | 25% |
| twenty five point zero six | 25.06 |

AM/PM is converted to 24-hour time only when specified. The rules do not guess a
month, year, or whether an ambiguous time is in the morning or afternoon. Dates
use named months to avoid day/month ordering ambiguity. Existing numeric syntax,
code, URLs, email addresses and paths are preserved. This is a bounded English
formatter, not a full interpretation engine: unusual number constructions,
spoken telephone digit sequences and relative dates may remain unchanged.
Inputs over 50,000 characters bypass this optional formatting step.

The feature lives in the replacement sidecar as `number_formatting`; existing
replacement and emoji settings are preserved. Punctuation inference and sentence
rewriting are not enabled by this switch.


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
