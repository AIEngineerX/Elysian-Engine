# Reference-led art direction without a fixed style

Constrain accidental identity drift; preserve deliberate creative variation. This is an operator workflow, not an automatic aesthetic validator, new compiler schema or generation authorization.

## Separate the authorities

Inspect actual reference pixels, including relevant face and contact crops. Assign each selected reference a role in an external production note:

- **Identity:** canonical face, silhouette, proportions, costume and deadpan personality. Keep the source identity pin and existing scene-equipment approval rules.
- **Finish:** the treatment chosen for this brief, such as eyelid texture, highlight shape or edge handling. Observe it rather than assuming that stylized means cartoon or that detail means photorealism.
- **Scene:** framing, environmental scale, posture, lighting or architecture. Borrow these intentionally without copying unwanted props, clothing changes or the entire composition.

One image may serve several roles, but say which features to retain and which not to transfer. A generated adaptation never silently replaces canonical identity. Reinspect existing references before asking for more or diagnosing a model limitation.

Select references anew for each brief. No permanent requirement for a particular close-up, tree, location, rendering medium or camera angle. For a source match, preserve the selected finish; for a requested style experiment, state the deliberate departure and review identity separately. Neither source matching nor identity preservation requires the source pose.

## Before generation

1. Write one visible organizing idea: an action, relationship or mood supported by concrete composition. A quiet scene does not need a joke, mascot or narrative twist.
2. Reject the first three obvious treatments. Choose a specific alternative that serves the brief, not novelty for its own sake. Check whether swapping in any generic character would leave the idea unchanged.
3. Describe physical relationships: body weight, reachable hands, equipment contacts, light direction and subject/environment scale. Prefer those over stacks of prestige adjectives or conflicting medium instructions.
4. Record intended variation and the likely failure to inspect. Keep identity, equipment, text and approval constraints distinct from optional art direction.
5. Confirm that the actual provider request includes the intended supported reference inputs. Mentioning an inspected image in prose does not attach it. Do not mislabel finish or scene sources as canonical identity merely to satisfy an interface.

The current compiler/adapter does not provide separate finish and scene reference roles; the still adapter accepts identity references only. Keep role notes outside the strict brief schema. If separate finish/scene conditioning is needed, follow the separately authorized [manual provider handoff](provider-handoff.md) with verified model capabilities and reference mapping. Do not invent schema fields or bypass adapter checks. Keep assets, provider identifiers and production notes outside this repository.

## Review the result, not the prompt

Inspect the final artifact and relevant crops. Record these decisions independently:

- **Identity:** compare face and expression as well as silhouette; matching armor cannot compensate for changed eyelids, pupils or facial proportions.
- **Concept or mood:** is the intended relationship visible without the prompt explaining it? If a prop misses its intended position, a successful render does not establish the intended joke.
- **Finish:** compare against the selected treatment or declared experiment, not a universal preference for realism, gloss or roughness.
- **Anatomy and contact:** verify visible limbs, grips, support and equipment ownership. Occluded straps or hands remain uncertain, not certified correct.

Use the existing `quality_review` fields for supported checks; record concept/mood and explicit user creative acceptance in the external production note, not invented schema keys. Technical QA, operator aesthetic assessment and user acceptance remain separate. Preserve all other applicable checks in [quality-review.md](quality-review.md).

Repair the failed dimension narrowly. A scene change is not a finish correction; extra texture is not a personality correction; higher resolution is not proof of better art direction. Keep useful choices stable while testing a hypothesis. Reinspect the changed artifact and invalidate affected reviews. No automatic paid retries, model switches or publication.

## Minimal external note

- Visible idea or mood:
- Identity authority:
- Finish reference and observed traits:
- Scene reference and borrowed traits:
- Deliberate variation / features not to transfer:
- Intended provider inputs and verified mapping:
- Likely failure:
- Artifact reviewed and independent review findings:
- User acceptance: pending / explicit acceptance / requested changes, with evidence.

This process improves specificity and diagnosability; it does not guarantee quality or prove absence of drift. Do not promote a single successful candidate into a permanent style rule.
