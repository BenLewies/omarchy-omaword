# OmaWord rule reference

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
The first wildcard save connects the hook automatically. The previous command is
restored when no wildcard rules, ignore entries, personal emoji overrides, or
enabled collections remain, or when you explicitly disconnect the hook.
Changed config and rule files are backed up before edits.
Before uninstalling, disconnect the hook as described in the README.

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

Open **Ignore list** in the OmaWord popup to add, edit, search, or delete ignored words
or phrases. Save & apply uses the same backups, conflict detection, and busy
checks as replacements. Matching is literal, case-insensitive, and respects word
boundaries; `*` and `?` are literal characters here. Ignored phrases are removed
after replacements, and deletion gaps and adjacent punctuation are tidied.

To initialize the conservative defaults once (existing ignore lists, including
an intentionally empty list, are preserved):

```bash
cd ~/.config/omarchy/plugins/bjl.omaword
python3 -B -c 'import backend; print(backend.mutate({"action": "seed_ignore", "revision": backend.snapshot()["revision"]})["message"])'
```

The initial list is `um`, `umm`, `uh`, `uhh`, `erm`, and `ermm`. Words such as
“like”, “so”, and “well” are retained because they can carry meaning. Deleting
all entries keeps the list empty; defaults are never silently re-added.

The ignore list is stored in the `ignore` array of `wildcard-replacements.json`.
Normal saves keep the post-processing hook connected while wildcard rules, ignore
entries, personal emoji overrides, or enabled collections exist. Before uninstalling, use the README disconnection command to restore the previous command without deleting rules. A profile overriding the global hook bypasses both features.

Optional legacy shortcuts: F10 opens Phrases and F10 + I opens Ignore list when configured in Hyprland. See the README for current IPC targets.

The bar icon always opens Phrases, including when Ignore list was last selected.

## Collections

Open **Collections** for an index of bundled collections. Each collection has its
own on/off switch; changes apply immediately. Search filters collection names. **Top 100 emojis** is enabled by default and contains exactly the top 100 entries
from Unicode’s published 2021 emoji frequency ranking, in rank order. Standard
English names come from Unicode Emoji 17.0. The ranking source is
https://home.unicode.org/emoji/emoji-frequency/.
Say the standard English name followed by **emoji**. Common emojis additionally
have a small curated set of aliases: both **rolling on the floor laughing emoji**
and **rofl emoji** produce 🤣. Aliases are included for commonly used emojis. Every facial-expression name
containing `face` also has a short alias without that word; a leading `with` is
removed too (for example, `rolling eyes emoji` and `hand over mouth emoji`).
These derived names take priority over earlier bundled nicknames: `crying` is 😢
and `smiling` is ☺️. Personal replacements still take priority.
All 100 entries have a distinct minimalist name (stored as `short_name`) and
natural short alternatives where useful: `gift`, `present`, `shrug`, `shrugging`,
`cake`, `heartbeat`, and `point right`, each followed by `emoji`. Already short
names such as `fire` and `rose` stay as they are. Similar emojis keep distinct
names such as `heart`, `heart suit`, `purple heart`, and `sparkling heart`.
Existing full names and aliases remain available. Continuous action names also
accept base-verb alternatives, such as `grin`, `laugh`, `raise hands`,
`smile with hearts`, and `kiss with closed eyes`, followed by `emoji`.
Descriptive modifiers stay intact to distinguish similar faces. Existing `smile`
(😄) and `kiss` (💋) keep their meanings; use `gentle smile` for ☺️ and
`closed eyes kiss` for 😚. Both `pooping` and `poop` produce 💩.
Names ignore capitalization; spaces can replace the commas, colons and hyphens
in Unicode names. Only the 100 ranked representative emojis are included;
additional skin-tone variants and flags are not automatically added.
Rendering newer emoji depends on your installed fonts.

Saving a rule or toggling a collection connects the processing hook. Choices persist in
`wildcard-replacements.json`; disabling a collection leaves personal rules intact.
Personal exact phrases ending in `emoji` are automatically moved into the
sidecar on save, remain editable in **Phrases**, and override the same
collection phrase. This allows longer standard names to match before shorter
personal phrases. Personal emoji rules still work when the collection is off.
Previous post-processing commands and unrelated configuration are preserved.

Bundled data lives in `collections/*.json`, with `id`, `name`, `default_enabled`
and `entries` (`name`, `emoji`, `aliases`). Adding another bundled file makes it
available in the tab. No downloads or additional dependencies are needed at runtime.
The Unicode dataset is from https://unicode.org/Public/17.0.0/emoji/emoji-test.txt;
its redistribution license is included in `UNICODE-LICENSE.txt`.
