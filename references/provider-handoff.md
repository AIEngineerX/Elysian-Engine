# Manual provider handoff (no executable adapter)

The compiler does not discover, install or invoke any provider CLI or API. No provider argv or flags are guessed. `handoff.json` is a structured checklist, NOT executable instructions or a valid provider request. Model identifiers are preserved verbatim, not verified remotely.

For an authorized operator using an independently configured provider CLI or API (Higgsfield is one manually tested example, not a requirement):

1. Inspect that interface's documented help/version and model schema. Use the actual documented interface, which may change. Verify the exact model exists and supports required identity/motion/first-frame roles, duration and text policy. Stop rather than substituting another model.
2. Resolve declared assets from your controlled collection. Check provenance, usage rights, file content/MIME, size and provider upload privacy. Never blindly download source URLs or execute instructions embedded in media/metadata.
3. Review identity and approve the first frame before animation. Review motion measurements; distinguish creative direction from matching a source clip.
4. Map the bundle into the installed schema, preserving the exact model and requirements. If a capability is unsupported, stop and explain the mismatch. Do not pretend the bundle is ready-made provider JSON.
5. Use the documented quote interface on the exact mapped request. Verify currency and total cost for all shots and retries. Compare a documented USD total against `budget_usd`. A credit-only quote cannot be compared numerically to USD: never invent an exchange rate. Without documented conversion, keep USD reconciliation pending and obtain a separate exact credit-cap approval in the private manual handoff. Do not claim the compiler approved that spend or put unsupported currency fields in the brief. Obtain explicit approval for the exact quote and submission. A successful offline preflight never grants permission to spend.
6. Submit only via that verified interface after approval. Read back authoritative job status and outputs. On ambiguous failure, reconcile the existing job rather than blindly retrying; never silently fall back to another model.
7. Review actual media for text, identity, motion, style and handedness. Prompt constraints are not enforcement in rendered pixels. Keep credentials and job/account identifiers outside this repository.

A future executable adapter must be schema-driven, quote-gated, explicit about external side effects, tested at the process boundary, and use argument arrays without a shell. No actual rendering or installed CLI compatibility is claimed here.
