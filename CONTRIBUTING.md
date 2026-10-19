# Contributing

Use a separate clone for development so changes do not hot-reload your daily desktop.
Run `python3 -B -m unittest discover -s tests -v`, `python3 scripts/check_release.py`,
and `omarchy plugin validate .`. The shell validation requires Omarchy.

Tests use temporary configs and mock service operations. Add regression coverage
for matching, hook preservation, or file-write changes. Test popup changes on
Omarchy with keyboard navigation, a narrow screen, and at least two themes.
Never include personal rules or transcripts in fixtures/screenshots.

For bug reports, include versions, exact/wildcard mode, a minimal invented phrase,
expected/actual output, and the popup error text. Search existing issues first.
For a feature request, describe the dictation task it would make easier.
