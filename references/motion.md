# Motion fidelity

Identity and motion are separate roles. A still can anchor appearance, not guarantee identity preservation, and cannot establish cadence, camera timing, foot contact, momentum or action rhythm. Set the output `mode` explicitly for production: AUTO has limited leading English request matching, not semantic understanding. "Stands still" no longer selects IMAGE; ambiguous image/video wording may require an explicit mode. See README for routing limits.

## Source-motion declarations

For a source-motion match, obtain authorized clips and actually review them. Set `match_source:true`, link a reviewed motion reference by `reference_id`, and supply nonempty `camera`, `timing`, `weight` and `action` descriptors. Keep measurements honest: a checkbox is only an attestation. This compiler does not read clips, count frames or verify timings.

- Omitted `motion_type` means `stepping` for compatibility. Explicit `stepping` is also accepted. Both require positive measured `cadence_steps_per_second` for source matching; their legacy free-text `timing` remains accepted.
- For a head turn, breathing, hold or other non-stepping action, explicitly set `motion_type: non_stepping`. Never invent steps per second. `cadence_steps_per_second` is forbidden, including zero/null and even when `match_source:false`.
- A non-stepping source match requires timecoded `timing`: semicolon-separated `start-ends description` beats, using nonnegative integer or decimal seconds (for example `0-0.5s anticipation`). Each range must have start < end, be ordered/nonoverlapping and stay within the brief's `duration_seconds` (default 4). Every beat needs a description; no trailing semicolon. Gaps are permitted, not proof of complete coverage. Only syntax and range bounds are checked, not whether the description matches the clip. Other motion types are rejected.

Synthetic example of the `motion` object for a four-second head turn (not measured production evidence):

```json
{
  "match_source": true,
  "motion_type": "non_stepping",
  "reference_id": "turn",
  "camera": "locked, no zoom",
  "timing": "0-1s anticipation hold; 1-3s slow head turn; 3-4s settle",
  "weight": "feet planted, torso stable",
  "action": "restrained head turn, deadpan expression retained"
}
```

This object belongs inside a complete brief with a reviewed `motion` reference whose ID is `turn`; use actual reviewed measurements instead of copying synthetic claims. The strict timing format applies only to non-stepping source matches. For mixed stepping/non-stepping action retain stepping cadence and describe the other beats in timing; do not label a walk as non-stepping to evade measurement. The compiler cannot detect semantic contradictions in prose.

## First frame and handoff

Declare at most one `first_frame` reference, regardless of review/approval. Approval requires that sole frame to be reviewed; zero first frames with approval false can compile only with pending animation gates. Review the first frame separately, obtain explicit approval and declare `layout: single_frame`. Sheets are identity references, never animation starts. Preserve approved scene equipment (left shield/right spear when present), stable anatomy and credible support/contact. Follow [staging-contact.md](staging-contact.md); approve movement adjustments with the exact frame, not as an implied consequence of still acceptance. Record camera locks or moves, anticipation, acceleration, hold and recovery. Equal-duration draft shot beats are not a fidelity analysis; refine them manually at provider handoff using the approved measurements.

No clip: use `match_source:false` and describe novel creative motion. Do not promise source fidelity. Compare any separately generated result to the reviewed clip before claiming a match. No automatic model fallback if the chosen model cannot express required timing or reference roles.

## Bounded actual-playback fluidity QA

Only review an actual artifact after separately authorized generation; this procedure authorizes no provider calls, spending, uploads or retries. Keep clips, local artifact identifiers and review records outside the public checkout.

1. Identify the exact result/version and confirm it decodes and plays at its intended frame rate. Watch the entire short clip once at normal speed, with intended audio if applicable. Judge pacing, anticipation, acceleration/deceleration, holds, settle and camera movement; note timecoded stalls, jerks, foot sliding, abrupt head rotation, flicker, identity changes and discontinuities. A deliberate hold is not automatically a defect.
2. Replay once at slow speed (for example 0.5x), then inspect at most three suspect intervals frame-by-frame. Watch for repeated/frozen frames, pose jumps, unstable pupils/helmet, prop swaps, warping and broken contact. Contact sheets or isolated frames alone cannot establish fluidity. If the player drops frames or cannot expose timing reliably, mark the result uncertain rather than blaming the render or declaring a pass.
3. For source matching, play the reviewed source alongside or sequentially at the same playback rate and compare the declared timecoded beats, action extent, camera and weight transfer; check stepping cadence only for stepping action. Note differing durations/frame rates and any mapping assumptions. Do not infer an exact match from a similar pose.
4. Stop after these two playback passes and up to three interval checks; record pass/fail/not_reviewed with artifact-specific, timecoded evidence under existing `temporal_continuity` and (when applicable) `motion_match` quality checks. Record audio separately. If uncertainty remains, leave review pending and ask for a capable reviewer or a narrowly scoped follow-up; no automatic regeneration loop. Re-review any changed artifact.

This bounded human procedure can miss defects and cannot guarantee fluidity, source fidelity or zero drift. A compiler exit code, prompt, declared timing or human pass never becomes machine-verified media quality or live-submission authorization.
