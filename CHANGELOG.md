# Changelog

## Unreleased

- Add optional recommended shortcut setup from OmaWord and the installation guide.
- Preserve occupied shortcuts, back up Lua configuration, validate changes, and provide managed shortcut removal.

## 2.0.0 — OmaWord

### Refined desktop experience

- Clear active tabs, a stronger visual hierarchy, and a dedicated phrase editor.
- Searchable emoji names and aliases, with spoken examples and expandable collections.
- A contextual Activate action when collections are disconnected.
- Retained drafts and a discard prompt before replacing unsaved work.
- Ctrl+S to save, Ctrl+F to search, and improved empty states and focus styling.
- Scrollable layouts for smaller displays.

### Introducing OmaWord


- Rename Voxtype Replacements to OmaWord: Your words. Your rules.
- New plugin ID `bjl.omaword`, repository `BenLewies/omarchy-omaword`, and microphone-and-sparkle bar icon.
- Broaden the interface from correction-only wording to personal phrases.
- Include bundled emoji collections, natural spoken aliases, personal emoji overrides, and punctuation cleanup developed since the previous release.
- Add an explicit Apply collections action for first-use setup.
- Add hook disconnection while preserving personal rules.
- Add MIT licensing, installation/removal guidance, and automated tests.

The existing Voxtype config and rule filenames are retained. Existing installations need their bar entries, shortcuts, and connected post-processing path migrated to the new plugin ID.
