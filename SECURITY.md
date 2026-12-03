# Security and privacy

This program parses local JSON and writes a new external directory. It never reads media, downloads URLs, imports source content, runs subprocesses or calls providers. JSON text and generated prompts remain untrusted data; human review is required before feeding them to agents/providers. Strict fields and no-text policy do not neutralize prompt injection or enforce output pixels.

Reference validation is syntactic, not a sandbox, MIME check or proof of rights. HTTPS is not a trust assertion. No signed/query-bearing URLs are accepted. Never commit private media, prompts, account IDs, credentials or output bundles.

Use an output parent controlled by you, not writable by untrusted users. Symlinks and existing destinations are rejected at check time, but portable path checks are not protection against concurrent malicious filesystem replacement (TOCTOU). Filesystem/disk errors may leave a partial new bundle; the tool never overwrites it on retry. The brief itself must be an ordinary trusted local file path; do not point it at devices, FIFOs or attacker-controlled mounts. Input size limits do not establish OS-level resource isolation.

Run `python3 tools/release_scan.py` before release and independently run an established secret scanner such as gitleaks. The bundled scanner checks the current tree, excludes Git metadata and detects selected obvious patterns/artifacts only. It does not inspect Git history, entropy, arbitrary account IDs, image metadata, provenance, every possible PII form or the validity of licenses. It is not an audit certificate. Review the exact staged/exported artifact and history separately before authorized publication.

For sensitive reports, use a private reporting channel offered by the repository host if available; do not put secrets or exploit-bearing private data in public issues. No reporting mailbox is bundled.
