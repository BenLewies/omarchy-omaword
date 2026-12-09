<div align="center">

# OmaWord

### Your words. Your rules.

**Speak naturally. Get text that sounds like you.**

Personal phrases, cleaner dictation, spoken emoji and a beautiful recording overlay — right in your Omarchy bar.

**Theme aware · Local text processing · No extra account · MIT licensed**

[Watch / download the demo](https://github.com/BenLewies/omarchy-omaword/raw/refs/heads/main/docs/demo/omaword-demo.mp4) · [Install](#install) · [Get started](#your-first-minute) · [Explore the features](#make-every-word-count)

</div>

## Less correcting. More expressing.

- **Get your words right.** Teach dictation your names, terminology and favourite phrases.
- **Say less, write more.** Turn a short cue into a signature or a passage you use every day.
- **Keep the meaning. Lose the fillers.** Leave out the “um”, “erm” and other phrases you choose.
- **Speak in emoji.** Say “thumbs up emoji” and get 👍, with 100 favourites ready to explore.
- **Make numbers readable.** Turn spoken English dates, times and percentages into useful text, locally.
- **See your voice.** A live waveform, countdown and transcribing indicator keep you in the flow.
- **Match your desktop.** The editor and recording overlay follow your Omarchy theme colours and fonts. Overlay motion respects your desktop’s reduced-motion setting.

OmaWord personalises **Voxtype**; speech recognition uses your existing Voxtype setup. OmaWord’s phrase processing and optional number formatting run locally, without an additional online service or language model.

## See it in action

[![OmaWord’s Listening overlay — watch the full demo](docs/screenshots/dictation-overlay.png)](https://github.com/BenLewies/omarchy-omaword/raw/refs/heads/main/docs/demo/omaword-demo.mp4)

**[▶ Watch / download the full OmaWord demo — 6 min 56 sec](https://github.com/BenLewies/omarchy-omaword/raw/refs/heads/main/docs/demo/omaword-demo.mp4)**

A real desktop walkthrough: dictate a passage, personalise phrases, remove fillers, insert emoji by voice, and adjust recording and formatting settings.

| Jump to | In the recording |
| --- | --- |
| 0:45 | Dictation with the live waveform and countdown |
| 3:00 | Personal phrases and matching rules |
| 4:30 | The Ignore list |
| 5:00 | Spoken emoji in action |
| 5:30 | Number formatting and recording settings |

Times are approximate. The links above open the full MP4 with audio directly, bypassing GitHub’s file preview. Depending on your browser, the video will play or download; if it downloads, open it in your video player. While this repository is private, sign in to GitHub with repository access first.

## Install

You’ll need:

- **Omarchy Quattro / 4.x** with the Quickshell `qs.Ui` plugin API.
- **Voxtype**, already configured for dictation, with `[text.replacements]`, `output.post_process.command`, and a user `voxtype.service`.
- **Python 3.11+** and systemd user services. TOMLKit 0.15.2 is bundled; there is no pip setup.
- An emoji-capable font for emoji rendering.

For recording controls, Voxtype must support `config set audio.max_duration_secs`. The timer follows Voxtype’s state file and overlay data. Voice-reactive animation also needs `voxtype-audio-bridge` and Voxtype’s audio socket; the countdown works without the bridge.

```bash
omarchy plugin add https://github.com/BenLewies/omarchy-omaword.git --enable
```

Or paste the repository URL into **Omaplug → Install**. Click the **OmaWord microphone-and-sparkle icon** in your bar. If it is missing, use Omarchy’s bar settings to add `bjl.omaword` to the right section.

### Set up recommended shortcuts

After installation, open OmaWord from the bar and click **Set up recommended shortcuts**. A terminal shows which shortcuts are available and asks before applying them. You can also start setup directly:

```bash
python3 -B ~/.config/omarchy/plugins/bjl.omaword/setup_shortcuts.py
```

| Recommended shortcut | Action |
| --- | --- |
| Hold F9 | Record while held; release to transcribe |
| Super+Ctrl+X | Toggle dictation |
| F10 | Open Phrases |
| Hold F10 + I | Open Ignore list |

Setup keeps existing shortcuts and skips conflicting groups. F10 and its I chord are installed together only when both keys are free. Dictation shortcuts require `omarchy-dictation`. Setup supports Omarchy’s Lua Hyprland configuration, backs up `bindings.lua`, reloads and checks the configuration, and restores it if validation fails. Running setup again does not add duplicate bindings. Installation alone does not change your shortcuts.

OmaWord is an independent community plugin. Marketplace discovery depends on an approved listing.

## Your first minute

1. Open **Phrases**. Put `my sign off` in **When I say** and your signature in **Write this**. Click **Save & apply**.
2. Open **Ignore list**. Add a filler you want to leave out, such as `um`.
3. Open **Collections** and click **Activate** to connect the bundled emoji collection on a fresh install. Individual switches also apply immediately.
4. Dictate with Voxtype as usual. Try **“my sign off”** or **“thumbs up emoji”**.
5. Open the **gear tab** to enable **Numbers, dates and times** or choose a recording limit.

Simply opening OmaWord does not change your configuration. A save, collection toggle, or **Activate** connects its processing hook. The emoji collection is selected by default.

## Make every word count

### Your names. Your phrases. Your shortcuts.

Fix recurring mishearings once, then keep talking. Personal phrases can correct a name or expand a short cue into reusable text.

<img src="docs/screenshots/phrases.png" alt="The phrase editor showing spoken patterns mapped to the correct name" width="600">

| What Voxtype hears | What you want | How to set it up |
| --- | --- | --- |
| `omar key` | `Omarchy` | Add a personal phrase |
| `my sign off` | `Kind regards, Ben` | Add a personal phrase |
| `um, let’s begin` | `let’s begin` | Add `um` to Ignore list |
| `thumbs up emoji` | 👍 | Activate Top 100 emojis |

Use **Exact match** for a literal phrase, or switch to **Pattern ∗** to catch variations. In a pattern, `?` matches one letter or number and `*` matches zero or more within a word. For example, `cr??? scan` → `Crediscan` catches “crazy scan”.

Matching ignores capitalisation. Wildcards only work in Pattern mode and stay within words. See the [rule reference](docs/RULES.md) for boundaries, precedence, aliases and collection details.

### Leave out the fillers

Choose the words and phrases you don’t want written. The Ignore list removes them and cleans up stray punctuation so your message reads more smoothly.

<img src="docs/screenshots/ignore-list.png" alt="The theme-aware Ignore list with filler phrases and a field for adding another" width="600">

### A little personality, by voice

Activate **Top 100 emojis**, search for a favourite, and explore its spoken names and aliases. Say **“heart emoji”** for ❤️ or **“laugh emoji”** for 😂.

<img src="docs/screenshots/collections.png" alt="The emoji collection with searchable spoken names and aliases" width="600">

### Dates, times and numbers that read naturally

Enable **Numbers, dates and times** in the gear tab. English formatting runs in the existing dictation hook, with no downloads, background model or network calls.

| Spoken text | Written text |
| --- | --- |
| the sixteenth | the 16th |
| sixteenth of December twenty twenty six | 16 December 2026 |
| half past two in the afternoon | 14:30 |
| at two thirty | at 2:30 |
| twenty five percent | 25% |
| twenty five point zero six | 25.06 |

Times without AM or PM keep their meaning; the formatter does not guess morning or afternoon. Named months avoid day/month ambiguity. Code, URLs, email addresses, paths and existing numeric syntax are preserved. This is a bounded English formatter: unusual number constructions, telephone digit sequences and relative dates may remain unchanged. Inputs over 50,000 characters bypass this optional step.

<img src="docs/screenshots/settings.png" alt="Settings with local number formatting enabled and a 300-second recording limit, using a cyan Omarchy theme" width="600">

### A recording overlay that belongs on your desktop

**Theme aware from the editor to the last second of dictation.** OmaWord uses your Omarchy palette and font, so its controls and overlay feel at home when you change themes.

The floating **Listening** overlay brings together a voice-reactive waveform and a **minutes:seconds countdown**. Stop speaking and it switches to **Transcribing**, then fades away when processing finishes. The bar highlights the last **10 seconds** to help you wrap up.

![OmaWord’s themed Listening overlay with waveform and recording countdown](docs/screenshots/dictation-overlay.png)

Choose a recording limit of **5 seconds to one hour** in the gear tab; `300` gives you five minutes. Apply changes while dictation is idle. The overlay stays on the screen where recording started, does not take keyboard focus, and lets clicks pass through. Remaining time is an estimate; Voxtype controls the limit.

<details>
<summary><strong>Use OmaWord’s overlay instead of Voxtype’s original waveform</strong></summary>

Run these once while dictation is idle:

```bash
voxtype config set osd.enabled false
systemctl --user restart voxtype.service
omarchy restart shell
```

Keep OmaWord enabled in the bar. After an update, `omarchy restart shell` loads the new overlay if needed. To restore the original waveform, set `osd.enabled` back to `true` and restart `voxtype.service` while idle.

For troubleshooting, `omarchy-shell bjl.omaword.overlay status` reports recording state, countdown, screen, visibility and audio level.

</details>

## A few thoughtful details

**Automatic backups.** Saves preserve unrelated TOML settings and comments. Existing post-processing commands run before OmaWord’s processing. Finish recording before saving; reload first if another program has edited the configuration.

**Drafts that stay with you.** Closing the popup retains unfinished edits. Changing tabs, selecting another phrase, starting a phrase or reloading asks before discarding them.

**Keyboard friendly.** In Phrases and Ignore list, use **Ctrl+N** for a new phrase, **Ctrl+S** to save, **Ctrl+F** to search and **Escape** to close. Search also works in Collections; phrase shortcuts and search are disabled in Settings. Use Omaplug’s **Keyboard shortcut** action to bind the popup.

[Configuration, shortcuts and migration details](docs/CONFIGURATION.md) · [Matching rules and collection reference](docs/RULES.md)

## Remove

If you used recommended shortcut setup, remove its managed bindings first:

```bash
python3 -B ~/.config/omarchy/plugins/bjl.omaword/setup_shortcuts.py --remove
```

Then disconnect OmaWord’s processing hook. This restores the previous command and keeps your personal rules for a future reinstall:

```bash
cd ~/.config/omarchy/plugins/bjl.omaword
python3 -B -c 'import backend; print(backend.mutate({"action": "disconnect", "revision": backend.snapshot()["revision"]})["message"])'
```

If the command reports an error, resolve it before continuing. Remove any OmaWord keyboard shortcut, then remove the plugin:

```bash
omarchy plugin remove bjl.omaword
```

Exact replacements already stored in Voxtype remain active. To remove those too, delete unwanted phrases in OmaWord before disconnecting. Rule files and timestamped backups are retained. See the [configuration guide](docs/CONFIGURATION.md) for paths and migration from Voxtype Replacements.

## Development

```bash
python3 -B -m unittest discover -s tests -v
```

Tests use temporary configuration files and mocked service calls, covering configuration preservation, conflicts, exact and wildcard rules, ignore lists, emoji, punctuation, local formatting and hook disconnection.

## License and credits

[MIT License](LICENSE) · Copyright (c) 2026 Ben Lewies.

Bundled TOMLKit retains its [MIT license](vendor/tomlkit-0.15.2.dist-info/licenses/LICENSE). Emoji data retains the [Unicode license](UNICODE-LICENSE.txt), using Unicode’s 2021 frequency ranking and Emoji 17.0 names. See the [rule reference](docs/RULES.md) for sources. The demo is a recording of OmaWord on the maintainer’s desktop.
