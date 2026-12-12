# Contributing

Keep changes small, original, portable and testable with Python's standard library. Keep the two pinned assets intact. Do not include additional media, private production material or account details. Follow AGENTS.md and the character/motion distinction in SKILL.md.

Before review:

```sh
python3 -B -m unittest discover -s tests -v
python3 tools/release_scan.py
```

Run the README quickstart with a fresh output directory outside the repository. Add real subprocess regressions for CLI changes; do not mock the compiler. Inspect the resulting JSON and prompt, not only return codes. Preserve strict unknown-field rejection, exact model identity, finite positive budgets, no-text default and no-overwrite behavior.

Release gate: independent source/privacy/license review, established secret scanner over intended publication scope/history, clean exported-tree tests, reviewed documentation and explicit owner permission. Tests and heuristic scans do not authorize publication or paid rendering. Hosted CI and live provider integration are not included in this initial slice. Do not guess Git author identity or create/push a remote as part of local development.
