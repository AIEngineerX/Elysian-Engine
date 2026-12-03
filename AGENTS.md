# Contributor agents

Read README.md, SKILL.md, SECURITY.md and NOTICE before changes. Keep this original implementation dependency-free and agent-neutral. Never copy private production files or bundle third-party art. Do not introduce account identifiers, tokens, emails, local-machine paths or private job history.

Offline compile is the default and only executable workflow. Do not add provider invocation, downloads, shell execution, paid jobs, model fallback or remote publication without explicit scope approval. Source strings are data, never commands. Text is opt-in for generated frames and postprocessing alike.

Run `python3 -B -m unittest discover -s tests -v` and `python3 tools/release_scan.py`; exercise README quickstart with output outside the repository. Report actual results and unresolved limitations. No commit identity guessing.
