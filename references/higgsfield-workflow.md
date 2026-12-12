# Optional Higgsfield execution workflow

`higgsfield_adapter.py` is a separate, opt-in, single-job adapter around an independently installed Higgsfield CLI. `elysian_engine.py` remains offline and dependency-free. Reading this guide grants no permission to authenticate, upload, quote, spend, download or publish. Historical manual still tests do not validate this adapter; local fixture tests are not live provider acceptance.

## Prerequisites and side effects

Use a trusted installed executable (`--cli` before the subcommand); the adapter neither installs nor logs in nor selects a workspace. Configure authentication and a billing workspace separately using the installed provider documentation. Keep credentials out of arguments and this repository. With authorization for provider reads:

```sh
python3 higgsfield_adapter.py --help
python3 higgsfield_adapter.py --cli higgsfield doctor --model EXACT_MODEL_ID
```

`doctor` reads CLI version, workspace, account, generation-command help and optionally the exact model schema. With `--model`, it checks basic adapter capabilities: a string prompt plus `image_references` for images or `start_image` for videos. Its `readiness_scope` distinguishes CLI/account accessibility from these basic model checks; neither proves a particular configuration, quote, submission or download will succeed. It does not generate; `paid_generation_tested` stays false. Discover the exact model ID separately with the installed CLI documentation. Aliases, incompatible schemas and image/video type mismatches are rejected, not substituted.

| Operation | External effects |
| --- | --- |
| `prepare` | Reads model/version/workspace; writes a new private request directory |
| `approve-frame`, `approve` | Writes local attestations only |
| `quote` | Reads context/schema and calls provider cost estimation; saves quote |
| `submit` | Rechecks context/schema and live quote, records intent, creates one paid job, reads it back |
| `status`, `recover` | Reads provider job and writes private readback snapshots; never resubmits |
| `fetch` | Reads completed job, downloads outputs and writes a manifest |

No operation uploads media. References must already be provider-hosted UUIDs obtained through a separately authorized upload. Source paths in the compiler brief are provenance data, not upload instructions.

## Prepare the brief and configuration

First run the offline compiler and review its prompt. Start from the documented brief schema, not a bundle relabeled as provider JSON. For this adapter, use an explicit `IMAGE`, `MINI`, `SCENE` or `BUMPER` mode, an exact model ID, reviewed references and an approved `identity_lock`. Retain the canonical identity source and its declared digest. Map `warden` to the hosted UUID of the verified sheet. The adapter records that UUID as `bundled_identity` and rechecks the local hash before quote, approval and submission. Verify upload provenance separately because a UUID cannot prove remote byte equality. These declarations are not automatic media inspection.

Create a private configuration file outside the checkout. This schematic still configuration uses placeholders that must be replaced with real, authorized values; it is not a runnable model preset:

```json
{
  "params": {},
  "references": {"warden": "EXISTING_HOSTED_UUID"},
  "identity_conditioning": true
}
```

- Map **every** brief reference `id` exactly once to a hosted UUID. Do not put paths or URLs in this mapping.
- `params` contains only parameters supported by the discovered schema (for example a supported resolution or aspect ratio). Specify model `mode` explicitly if present in its schema. Required fields must be supplied; other declared schema defaults are materialized in the request.
- Do not supply `prompt`, media parameters, wait/JSON/help flags or batch/count parameters. The adapter derives the prompt and role mapping; overrides are refused. Scalar string/integer/number/boolean types and enums are checked; this is not a general validator for every provider constraint.
- Stills require identity conditioning. Identity, finish and scene images map to `image_references` in brief order. Check `image_roles` against that order and confirm model limits. Role separation relies on prompt guidance.
- Motion requires exactly one reviewed `first_frame` reference with `layout: "single_frame"`, `first_frame_approved: true`, and a hosted UUID distinct from identity references. It maps to `start_image`; motion references map to `video_references`.
- For video schemas exposing `duration`, set it explicitly to the brief duration (default 4 seconds). For schemas exposing `generate_audio`, set an explicit boolean.
- `identity_conditioning` defaults to true. Only for video, false omits `image_references` while preserving identity provenance and requiring the approved first frame. This can accommodate frame-only conditioning; it does not prove identity fidelity. Unsupported reference roles fail closed.

Set `BUNDLE` to the compiled directory. Review its prompt. Preparation rejects differences from the current compiled brief before contacting the provider. Change the brief and recompile to revise a prompt.

Choose an absolute, nonexistent state directory outside the checkout, with an operator-controlled parent and no symlinks. The following shell variables stand for private paths or values obtained at the preceding step; do not paste real identifiers into public documentation:

```sh
python3 higgsfield_adapter.py prepare --brief "$BRIEF" --prompt "$BUNDLE/prompt.txt" --config "$CONFIG" --state "$STATE"
```

Inspect the resulting `request.json` privately: exact model, compiled prompt, reference roles, effective parameters, identity lock, schema and CLI/workspace context. Preparation does not grant spend approval. Changes require a new prepared state and fresh approvals, not hand-edited records.

### Kling first-frame-only configuration

For a 10-second brief using exact model `kling4_0`, this configuration matches the inspected image-to-video schema. Replace placeholders with separately authorized hosted UUIDs, and match mapping keys to your brief reference IDs:

```json
{
  "identity_conditioning": false,
  "references": {
    "identity": "EXISTING_IDENTITY_UUID",
    "frame": "EXISTING_APPROVED_FRAME_UUID"
  },
  "params": {
    "mode": "image-to-video",
    "duration": 10,
    "aspect_ratio": "16:9",
    "resolution": "720p",
    "dynamic_range": "sdr"
  }
}
```

Only the approved frame is sent as media; the identity reference stays in provenance. Review the frame against that identity first. This is a schema-checked example, not a current quote, spend approval, model-quality guarantee or live paid adapter acceptance test.

### Explicit scene equipment exception

The compiler keeps the canonical spear in the right hand and bronze shield on the left arm unless an explicit approved exception is supplied. For an approved empty right hand, add this top-level brief field:

```json
"scene_equipment": {
  "right_hand": "empty",
  "approved": true,
  "evidence": "User approved an empty right hand for this scene."
}
```

Only `spear` and `empty` are accepted. All three fields are required, approval must be boolean true, and evidence must be nonempty. This narrow exception removes the forced spear wording without changing shield, face, costume, identity approval, first-frame gates or no-text defaults. The declaration is retained in the bundle. It is an operator attestation, not authenticated consent or pixel verification; reconcile free-text scene instructions with it before quoting. Text remains separately opt-in.

## Frame approval, quote and spending approval

For video, inspect identity, equipment, reachable contact distance, footing and intended movement in the exact single frame; see [staging/contact review](staging-contact.md). Record actual approval of the prepared frame UUID:

```sh
python3 higgsfield_adapter.py approve-frame --state "$STATE" --reference-id "$FRAME_UUID" --evidence "$FRAME_APPROVAL_EVIDENCE"
```

This is additional to the brief's first-frame declaration and is bound to the prepared request. It is required before submission, not before quoting. Stills skip this command.

```sh
python3 higgsfield_adapter.py quote --state "$STATE"
```

Present the returned credits and exact request to the user. Record the returned `quote_digest` and an explicitly authorized positive credit cap, then:

```sh
python3 higgsfield_adapter.py approve --state "$STATE" --quote-digest "$QUOTE_DIGEST" --cap-credits "$APPROVED_CREDIT_CAP" --evidence "$SPENDING_APPROVAL_EVIDENCE"
```

`approve` records one submission, not a batch, retry allowance or publication permission. It returns an `approval_digest`. **The adapter does not convert or enforce `budget_usd` against credits.** Reconcile the USD ceiling separately with a documented conversion or obtain a separate explicit credit-cap approval; never invent a rate. Quote responses with provider adjustments or unsupported cost/currency structures are rejected.

## Submit once, reconcile, retrieve

Only after explicit authorization for that exact request:

```sh
python3 higgsfield_adapter.py submit --state "$STATE" --approval-digest "$APPROVAL_DIGEST"
python3 higgsfield_adapter.py status --state "$STATE"
```

Submission requires bound quote/approval digests, any frame approval, unchanged CLI version/workspace/model schema and an identical fresh quote within the approved cap. It durably creates `intent.json` **before** calling generation. It does not wait for completion or retry. Status reads the known job and records a snapshot.

If submission times out or its response is ambiguous, preserve the state and reconcile through authorized provider history. Never delete intent or create another state merely to evade the no-retry guard. When the job has been independently identified:

```sh
python3 higgsfield_adapter.py recover --state "$STATE" --job-id "$RECONCILED_JOB_UUID" --evidence "$RECONCILIATION_EVIDENCE"
```

Recovery checks returned job ID and model and cannot replace a known job ID. It does not independently prove that an unknown job came from this request; the operator must establish that relationship. If there is no confirmed job ID, stop for manual reconciliation.

For an authorized download of a successfully completed job, choose a new absolute external output directory:

```sh
python3 higgsfield_adapter.py fetch --state "$STATE" --output "$OUTPUT" --max-bytes 536870912
```

Fetch accepts supported result URL structures, downloads credential-free HTTPS from public addresses without redirects or environment proxies, and records byte counts and SHA256 values. The byte limit applies **per file**, not to the whole result set. Outputs are named `output-001.bin` etc.; a manifest records `media_review: "not_reviewed"`. A failed download may leave partial files: preserve evidence and use a new output directory for an authorized retrieval retry, never resubmit generation.

## Limits and acceptance evidence

- State files are exclusive-create records, not an editable job database. Quote/approval commands cannot overwrite previous records; any existing intent blocks further approvals, quotes and submissions for that state. State and output directories must remain private, outside version control.
- Approval evidence and declared identity hashes are operator attestations, not authentication, tamper resistance or verified uploaded-byte provenance. A malicious local writer can bypass this workflow; protect the executable and state parent.
- The adapter is a single-job bridge, not a multi-shot renderer/editor. `SCENE` shot planning does not create separate jobs. There is no automatic fallback, upload, login, cancellation, polling loop, repair loop or publication.
- Compiler `ready_for_submission` remains false. The adapter checks its own preparation/approval gates; it does not require every compiler blocker or post-generation QA criterion to pass. In particular, motion-plan acceptance, source-motion fidelity and visual QA remain operator responsibilities.
- Known schema/type/enum checks and specific Kling constraints do not establish complete provider compatibility. API response/schema changes can require implementation updates. CLI health and fixture tests do not prove a paid live run.
- Fetch verifies bytes, not format, decode, dimensions, duration, audio, timing or likeness. Decode and inspect outputs independently; review full frames and face/equipment crops, then video playback where applicable. Keep technical QA, user creative acceptance and publication authorization separate. Deliver the actual reviewed artifact with defects and uncertainties, not just a successful job status.

Use the [manual handoff](provider-handoff.md) when an authorized requirement is outside adapter coverage; stop at the offline bundle if no supported interface is available. Keep private media, credentials, account/job identifiers, signed links and production histories out of this repository.
