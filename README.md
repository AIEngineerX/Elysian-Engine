# Elysian Engine

See [production validation](references/production-validation.md) for successful manual 2K/4K still tests, review limits, and the repeatable verification procedure.

An unofficial, agent-neutral community skill and offline brief compiler for character-consistent Elysian stills and motion. Original Python standard-library core; Python 3.9+. Offline compilation needs no package installation, credentials, downloads or provider calls. Optional live execution is a separate, explicitly authorized integration; see [provider handoff](references/provider-handoff.md).

**The core compiles production briefs, not images or video.** No claim of source-motion fidelity is possible without reviewed motion clips and measured descriptors. No visible text or logos by default, including postprocessing. No automatic model fallback.

## Start here: meaning before motion

Elysian is the Warden: an ancient, unimpressed gatekeeper in a fast-moving world. Read [the lore guide](references/lore.md) for the site-established story, proposed scene ideas and boundaries. Keep invented battles/resurrection labeled as user fiction. Speed in the setting does not require frantic movement or a changed face.

## How it works

```mermaid
flowchart TD
    A[Agent reads skill and lore] --> B[Inspect permitted original identity reference]
    B --> C[Write still brief]
    C --> D[Offline inspect / preflight / compile]
    D --> E[Review prompt and provider schema]
    E --> F[Quote exact job and obtain spending approval]
    F --> G[Operator submits to selected provider]
    G --> H[Download, decode and visually inspect result]
    H --> I{Creative review}
    I -->|Fail or uncertain| J[Report defect and propose narrow repair]
    J --> C
    I -->|Accepted still| K[Deliver still]
    K --> L{Motion requested?}
    L -->|No| M[Done]
    L -->|Yes| N[Plan motion using approved single frame]
    N --> O[Compile motion brief and repeat approval gates]
    O --> P[Generate and review motion, continuity and audio]
```

**The engine handles offline brief compilation.** An agent or human handles provider selection, authorization, generation and visual review. A repair requires fresh approval before another paid job. Still acceptance does not approve motion. No visible text by default.

## Proven still result

![Reviewed Warden storm-gate still: teal guardian with readable pupils, spear and bronze shield beneath a rain-soaked stone arch](assets/warden-storm-preview.jpg)

*An accepted result from the manual reference-first workflow, not an image rendered by the compiler.* Nano Banana 2 (`nano_banana_flash`), requested **4K, 16:9**; original PNG decoded at **5504 × 3072**, with an observed cost of **3 credits**. The image above is a metadata-free, resized JPEG preview, not the original-resolution file.

Review found recognizable identity, readable pupils, the deadpan expression and no visible lettering. Armor/helmet interpretation and an occluded shield grip remain limitations; this is **not proof of zero drift or validated motion**. The scene is creative interpretation, not additional canon. See [production validation](references/production-validation.md) for the procedure and review limits. Character/art rights are separate from the code's MIT license; see [NOTICE](NOTICE).

The compiler keeps lore in `bundle.json` under `story_baseline`. The prompt carries visual direction, the supplied idea and text restrictions. Review lore separately. Put story intent and any fiction label in `idea`; do not add undocumented JSON fields.

## Prerequisites and agent support

- **Read/plan:** any assistant that can read Markdown can follow `SKILL.md`. Automatic skill discovery varies by agent; give it the repository path explicitly.
- **Run offline:** Python 3.9+, file access and command execution. Standard library only; no account, API key or paid service required.
- **Generate media:** a separately configured provider and authorized account, supported model, permitted reference assets, upload access and explicit quote approval. Cloning this repository does not install a provider, connect an account or authorize calls. See the [optional Higgsfield workflow](references/higgsfield-workflow.md) for the runnable adapter commands, configuration and approval gates.
- Agent-neutral does not mean every agent integration has been tested. Manual still generation has been validated; cross-agent and cross-platform rendering compatibility has not.
- The offline suite passed on Python 3.9.6, 3.11.15 and 3.13.14 on macOS (21-test revision) and, in its 26-test form, on Python 3.13.18 on Linux. The video-fix 29-test suite also passed on Python 3.9.6 on macOS. This verifies the CLI contract, not agent instruction-following or Windows compatibility. The quickstart below uses POSIX shell syntax; other shells should invoke the same Python CLI with a new absolute external output path.
- No zero-drift guarantee: source identity guidance and review gates reduce risk, but the compiler never inspects rendered pixels. An agent without image inspection must hand visual QA to a capable reviewer, leave checks pending, and never claim no drift.

For clone/setup instructions and capability-specific limitations, read [agent setup](references/agent-setup.md). Native skill registration is runtime-specific, not a universal install command. Ordinary ChatGPT chat cannot install or run this repository.

## Give this to your agent

Copy this prompt and provide the local repository path:

> Read README.md and SKILL.md in the Elysian Engine checkout, then follow their linked guides. Help me create one text-free still. Start with examples/still.json; ask for my scene idea and inspect the bundled Warden sheet. Keep extra private media and output outside the checkout. Inspect the original character before writing the brief, label invented scenes as creative interpretation, and retain readable pupils and the deadpan expression. Validate and compile into a new external output directory. Explain pending review gates. Do not install services, upload references, spend, animate or publish without separate approval. If you cannot run commands or inspect images, say which steps require a human operator.

## Optional online execution

For an installed, authenticated Higgsfield CLI, start with:

```sh
python3 higgsfield_adapter.py doctor --model kling4_0
```

Then follow the [Higgsfield walkthrough](references/higgsfield-workflow.md): **prepare → approve frame → quote → approve spend → submit once → status → fetch → review**. The adapter runs provider commands; it is not just a prompt export. It never installs services, uploads references or grants itself spending permission. Hosted references and explicit approvals are prerequisites. Real CLI readiness/schema and existing-job readback have been checked; paid submission through this adapter and output downloading have not been live-tested.

## Quickstart

From the repository root:

```sh
python3 elysian_engine.py inspect examples/brief.json
python3 elysian_engine.py preflight examples/brief.json
# Choose an existing writable parent OUTSIDE this checkout.
# This portable command creates only the parent, not the bundle directory.
WORK="$(python3 -c 'import tempfile; from pathlib import Path; print(Path(tempfile.mkdtemp(prefix="elysian-")).resolve())')"
python3 elysian_engine.py compile examples/brief.json --output "$WORK/bundle"
python3 -B -m unittest discover -s tests -v
python3 tools/release_scan.py
```

Output: `bundle.json` (validated brief-derived plan, shots, prompt, blockers), `prompt.txt`, `handoff.json` (manual adapter checklist). Output must be a NEW absolute directory outside this repository, with an existing parent, no symlink components and no `..`. Existing directories are never reused. A failed write may leave a partial directory; inspect it and choose a fresh path. Output has no timestamps and is deterministic for the same input. Exit 0 means valid/compiled, **not ready to submit**; malformed input or filesystem failure exits 2. `inspect` shows the full version 2 bundle. `preflight` summarizes blockers, review status and `setup_required` for AUTO mode, the example model ID and unreviewed references. Both commands stay offline. Version 2 omits motion, frame approval and shot timestamps from IMAGE bundles. The adapter now requires the reviewed `--prompt` file. Validation errors name the failing object (for example `motion: unknown fields: "speed"`) and stop at the first problem. IMAGE prompts omit motion and first-frame directions.

### Bundled Warden identity

The default [production sheet](assets/identity/elysian.webp) and [manifest](assets/identity/manifest.json) travel with the checkout. Omit `references` for the default unreviewed `warden` identity or use the explicit examples. The compiler checks the sheet against its SHA256 manifest before inspection, preflight and compilation. A missing or mismatched sheet stops the command. The release scanner independently pins the approved bytes. Keep the sheet and its manifest together when installing the skill.

Inspect the sheet visually. After review, set its `reviewed` flag. For an approved handoff use the reported `reference_id` and `sha256` in the brief's `identity_lock`, with explicit approval and evidence. Replace the example model ID with the exact installed model. Attach the verified sheet as identity conditioning and confirm the actual provider mapping. Neither a hash match nor cloning the project grants upload, redistribution or spending permission. See [NOTICE](NOTICE).

## Brief contract

For a still-only starting point, use [examples/still.json](examples/still.json); the quickstart commands accept it in place of `examples/brief.json`. For motion planning, see [examples/brief.json](examples/brief.json). Unknown fields and duplicate keys are rejected at every object boundary. Maximum input: 256 KiB.

| Field | Contract |
| --- | --- |
| `idea` | Required nonempty creative direction, max 8000 characters. Treated as untrusted data. |
| `model` | Required exact nonempty string, no surrounding whitespace, line breaks or other non-printable characters. Not an executable command. |
| `budget_usd` | Required finite positive JSON number; bool/string/zero rejected. A ceiling, not a quote. |
| `mode` | AUTO (default), IMAGE, MINI, SCENE, BUMPER. |
| `duration_seconds` | Positive number up to 120; default 4. Each video shot must span at least one millisecond after rounding. Ignored for IMAGE. |
| `references` | Optional. Defaults to the bundled sheet. An explicit list replaces the default and must contain 1–32 objects with unique `id`, `role`, `source`, `reviewed`. An identity still is required. |
| `first_frame_approved` | Boolean default false; true requires exactly one reviewed first_frame. At most one first_frame reference is allowed, regardless of review/approval. |
| `motion` | Object with required boolean `match_source`; optional `motion_type`, `reference_id`, `cadence_steps_per_second`, `camera`, `timing`, `weight`, `action`. |
| `reference_forensics` | Optional object: required `observed_finish`, optional `production_family_hypothesis` and `exact_model_provenance` strings. Human evidence notes, not independently verified attribution. |
| `identity_lock` | Optional source identity reference ID and declared source-byte SHA256; approval defaults false. See [quality review](references/quality-review.md). |
| `render` | Optional after generation. Supply the exact `request_digest` and `artifact_sha256` as 64 hexadecimal characters each. |
| `quality_review` | Optional checks and evidence. Passes require the current `review_digest` from inspect. Missing applicable checks remain pending, never inferred passed. See [quality review](references/quality-review.md). |
| `text` | Default `{ "enabled": false }`. Only `{ "enabled": true, "content": "exact text" }` opts in. Content with false is rejected. |

Reference IDs use letters, digits, `_`, `-`, begin with a letter and have at most 64 characters. IMAGE accepts `identity`, `finish` and `scene` in attachment order. Video accepts `identity`, `first_frame` and `motion`. Use PNG/JPG/JPEG/WebP for stills and MP4/MOV/WebM for motion. Sources are relative media paths or credential-free HTTPS URLs without queries/fragments/nonstandard ports; traversal and ambiguous encoding are rejected. Only the exact path `assets/identity/elysian.webp` resolves in the checkout. Other paths describe the operator's external collection and are never opened. Extensions are syntax checks, not MIME verification.

Source-motion matching requires a reviewed motion clip linked by `reference_id` and nonempty `camera`, `timing`, `weight`, `action`. `motion_type` accepts only `stepping` (default for legacy briefs) or `non_stepping`. Stepping matches still require positive measured `cadence_steps_per_second`. Explicit `non_stepping` supports head turns, holds and other non-stepping actions: cadence must be absent (even zero is rejected), and source matching requires timecoded `timing` beats such as `0-1s hold; 1-3s turn; 3-4s settle`. Each semicolon-separated beat must contain a nonnegative decimal seconds range and description; ranges must increase, not overlap, and end within `duration_seconds` (default 4). Gaps are allowed, so passing validation does not establish complete coverage. These are declared measurements, not extracted or verified video metrics. See [motion](references/motion.md) for the full example and bounded actual-playback QA.

Still references may declare `layout: single_frame` or `layout: multi_panel`; first frames cannot be multi-panel. Legacy briefs remain valid with pending QA, identity-lock and undeclared first-frame-layout gates. Hash syntax and schema checks are machine checks; the compiler verifies only the bundled sheet bytes. Visual and audio quality require human review. Human passes cannot establish verified absence of drift or enable submission. Follow the [quality-review contract](references/quality-review.md) for source authority, evidence and text exceptions.

AUTO is a limited English request matcher, not semantic intent detection. Only leading output requests select special modes: `bumper`/`intro`/`outro` → BUMPER; `scene`/`storyboard`/`story in three shots` (one word for the count) → SCENE; `image`/`still image`/`still photo`/`portrait`/`poster` → IMAGE. Optional leading `create`/`make`/`generate` and `a`/`an`/`the` are recognized, case-insensitively. Mixed image/video vocabulary, unrecognized placement of image vocabulary, or a leading bare `still` fail with an explicit-mode instruction instead of priority guessing. Otherwise the legacy MINI default remains: "stands still and turns his head" never selects IMAGE. This is not general natural-language disambiguation: negation, quoted words, other languages and unsupported phrasing may fail or use MINI. Set `mode` explicitly for production, particularly descriptions containing incidental media words. SCENE prompts describe three beats (establish/action/settle), MINI a continuous action and BUMPER a reveal with a final hold. Explicit timing takes precedence over the default equal divisions in the prompt. The shot list remains advisory. This is a compact draft, not semantic choreography; refine it before handoff.

### USD budgets versus provider credits

`budget_usd` is a declared USD ceiling, not a provider-credit allowance or spend authorization. Example values are placeholders, not production approvals. The compiler does not quote jobs, convert credits or enforce live spending. If the provider quotes only credits, do not invent a USD conversion or call it within the USD budget. Keep the offline bundle pending and record a separately approved exact credit cap in the private manual handoff; only a documented conversion can reconcile the USD ceiling. No new currency fields are supported by the current JSON contract.

## Agent workflow and live handoff

Read [SKILL.md](SKILL.md) with any agent; no framework-specific installer is required. See [agent setup](references/agent-setup.md), [staging and contact](references/staging-contact.md), [motion](references/motion.md), [character](references/character.md), [repair](references/repair.md) and [provider handoff](references/provider-handoff.md). Review generated prompts before giving them to another model: free text can contradict policies, and prompt constraints do not guarantee visual compliance.

## Release and attribution

Run the tests and scanner before review. See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [NOTICE](NOTICE). The scanner is a heuristic working-tree check, not a secret audit or permission to publish. Compilation does not render media or publish anything remotely. The demonstration image documents a separately authorized manual generation workflow.
