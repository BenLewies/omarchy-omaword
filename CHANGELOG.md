# Changelog

## 1.2.0 — Release candidate

- Prevent repeated-star wildcard patterns from causing exponential backtracking.
- Add a disconnect command that restores the previous hook and retains rules.
- Keep exact-rule edits from reconnecting a deliberately disconnected hook.
- Handle plugin paths containing spaces and report missing Voxtype setup clearly.
- Add automated Python compatibility tests, licensing, removal instructions, and preview.

## 1.1.0

- Add Unicode-aware wildcard matching through Voxtype post-processing.
- Preserve and restore existing post-processing commands.

## 1.0.0

- Native bar popup for exact replacements, search, editing, and deletion.
- Keyboard shortcuts, config backups, conflict detection, and save/apply support.
