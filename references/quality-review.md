# Quality review and source identity lock

These optional fields extend the offline brief. Old briefs still compile, with identity approval and quality review pending. Exit 0 means valid JSON contract, not good media or permission to submit. `ready_for_submission` is always false.

## Pin the source authority

`identity_lock` accepts required `reference_id` and `sha256`, optional `approved` (default false) and `evidence`. The ID must select an `identity` reference: the canonical source identity authority, not an automatically promoted generated adaptation. The hash must be exactly 64 hexadecimal characters (either case, preserved exactly), declaring SHA256 of the original source file bytes, not a URL, filename, decoded pixels or a derivative. The compiler fills the bundled identity lock and checks the sheet against its manifest. For external sources, calculate the hash separately. The compiler never opens those paths.

Approval requires both a reviewed reference and a nonempty evidence note. A valid hash never grants approval. The bundle records the reference ID, source and hash. Only the bundled sheet receives `source_bytes_verified: true`. Approval remains a human declaration. Changing the source or its bytes requires a new pin and renewed human approval; the stateless compiler cannot detect a falsely reused hash or enforce historical immutability.

Compare production adaptations against this source authority; keep adaptation/finish choices in evidence and reference-forensics notes. Do not substitute a polished generated sheet for the source lock. Keep private evidence and assets outside the repository.

## First-frame layout

Still references optionally declare `layout: single_frame` or `layout: multi_panel`. Multi-panel sheets belong to `identity`; a multi-panel `first_frame` is invalid even if marked reviewed. Motion clips cannot carry a still layout. Legacy first frames without layout remain valid input but carry a pending layout blocker for animation. Approval and a reviewed single-frame declaration are both required before manual animation handoff; neither proves clean pixels. Inspect actual frames for labels, panel dividers and duplicated characters.

## Review contract

After generation, add a top-level `render` object with `request_digest` from the prepared request and `artifact_sha256` from the exact output file. For manual handoffs, hash the saved exact request record. Both values are SHA256 hex strings. Keep the original brief and set any audio scope before running `inspect`.

Inspect the actual output. Record the checks with evidence and copy the current output field `quality_review.review_digest` into the input field of the same name only for that review. The digest covers the brief including render identifiers, the compiled prompt and audio scope. A missing or mismatched digest resets passes to `not_reviewed` and keeps failures visible. The report sets `bound` when the supplied digest matches. Never refresh a digest to carry old passes forward without inspecting the new artifact.

`quality_review` accepts `review_digest`, `checks`, optional `audio_required` boolean and `audio_scope_notes`. `checks` is an object with these optional keys:

| Check | Human inspection required |
| --- | --- |
| `identity` | Face, silhouette, proportions, palette and costume against the pinned source. |
| `anatomy_props` | Limbs, hands, support/contact, scene-approved equipment, shield LEFT/spear RIGHT when present, prop continuity; see [staging checklist](staging-contact.md). |
| `reference_finish` | Observed material/rendering treatment, not assumed generator attribution. |
| `unwanted_text` | Frames and postprocessing: text, logos, labels, captions and watermarks. |
| `temporal_continuity` | Full motion: flicker, identity/geometry drift and inter-frame prop changes. |
| `motion_match` | Actual clip compared with reviewed source motion and measured descriptors. |
| `audio` | Actual audio, intended sound/voice, synchronization and unwanted content. |

Each check has required `status` (`pass`, `fail`, `not_reviewed`) and optional `evidence` text. Pass and fail require nonempty evidence. Omitted checks become `not_reviewed`; arbitrary status values and machine-verification claims in input are rejected. Notes should identify the inspected artifact/version, compared source, frame/time range and concrete observations. The compiler checks declared hashes only. It cannot authenticate reviewers or detect changed bytes behind an unchanged declaration.

Identity, anatomy/props, finish and unwanted text always apply. Temporal continuity applies outside IMAGE; motion matching additionally requires `motion.match_source:true`. Audio defaults required outside IMAGE. Explicit `audio_required:false` requires `audio_scope_notes` explaining a silent/no-audio scope; this is a human declaration, not track detection. `audio_required:true` can require review even in IMAGE mode for a separately scoped accompanying track.

Every output check retains explicit status, applicability, evidence, `basis: human_declaration` and `machine_verified:false`. Any failure, even on an otherwise non-required check, makes the overall review fail. Otherwise missing applicable passes mean `not_reviewed`; only all applicable passes yield `pass`. Passing QA does not clear the separate identity, first-frame, model, quote or authorization gates. Machine checks report schema validation separately from unperformed media inspection. `no_drift_verified` is always false: neither a declaration nor failed/pending checks can prove no drift.

## Technical integrity is not creative acceptance

Track technical QA and explicit user acceptance as separate decisions against the exact artifact. A decoded file, provider success or passed human QA does not mean the user accepted the scene. Record acceptance, requested changes or pending review in an external production record; do not invent an `accepted` field in the strict brief schema. Animation needs approval of the exact first frame and intended motion, including any adjustment for feasible contact. Changed framing, pose, support geometry or action invalidates affected approval and review.

A successful provider job, full decode or expected resolution does not prove identity retention. Compare facial invariants individually: matching the broad silhouette, helmet and costume cannot compensate for altered eyelids, pupils or expression. Approved energy or lighting effects do not authorize changing those features. Keep effects separate from the identity lock and record visible departures as failures rather than silently redefining the source.

Sampled frames support limited appearance checks, not full temporal continuity, motion timing, audio approval or an exhaustive absence-of-text claim. State the sampled range and leave uninspected dimensions pending. Inspect the final edited artifact separately: a clean generated clip can acquire unauthorized text during postprocessing.

## Text exceptions

`text.enabled:true` permits only the exact structured `text.content`, not extra sheet labels, logos or overlays. The effective policy is included in the quality report. Opt-in never auto-passes `unwanted_text`, and a failed text check remains failed. Inspect both generated imagery and later postprocessing. Do not use evidence notes as a policy override.

## Minimal pending example

Add this to an existing brief to record a known issue without implying that any other checks passed:

```json
"quality_review": {
  "checks": {
    "anatomy_props": {
      "status": "fail",
      "evidence": "Synthetic example: spear changes hands between inspected frames."
    },
    "identity": { "status": "not_reviewed" }
  }
}
```

This is a declaration contract, not an automatic visual scanner, renderer or approval service. Human media review remains necessary; no submission, spending or publication is performed.
