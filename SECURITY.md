# Security and privacy

This is a local editor for Voxtype, not a transcription engine. It never records
audio, sends transcripts to a server, collects telemetry, or requests root access.
It launches Python helpers and may restart only the current user's
`voxtype.service`, after a Save & apply or explicit disconnect action.

The plugin reads/writes Voxtype's config and its wildcard rule file. Writes are
validated, backed up, and replaced atomically per file. The two files are not a
single crash-atomic transaction; backups allow recovery after interruption.
The busy-state check reduces accidental recording interruption but is not a lock
against starting a recording concurrently with a save.

Wildcard setup preserves an existing post-processing shell command and executes
it first with the transcript on stdin. That command retains its original access
and may contact services if the user configured it to do so. Replacement text is
never executed as code. Only use post-processing commands you trust.

Omarchy plugins run inside an unsandboxed desktop shell. Marketplace validation
is not a security audit. Report security issues privately to the maintainer using
GitHub private vulnerability reporting when available. Do not attach real audio,
transcripts, API keys, or your complete config to public issues.

Supported release line: 1.x. Include the plugin commit, Omarchy and Voxtype versions,
and a minimal example using invented text in reports.
