# Character sheets, production adaptation and quality

The [bundled production sheet](../assets/identity/elysian.webp) is the project-designated canonical reference. Check its [manifest](../assets/identity/manifest.json) and inspect the sheet before use.

Maintain two distinct authorities:

1. **Canonical source identity sheet:** evidence for who the character is: face, silhouette, proportions, palette, costume and owned props. Review source provenance; do not infer new lore.
2. **Approved production adaptation:** an explicitly approved rendering/material/quality treatment for this production. It may improve finish or adapt style without replacing identity. A generated sheet is not automatically canonical or approved.

Compare the actual source and production sheet side-by-side before choosing. Review face crop, pale half-lidded eyes, mouth, helmet/crest shape, adult muscular proportions, armor/cape silhouette, sandals, bronze shield on LEFT arm and spear in RIGHT hand. Record disagreements and ask for approval of intentional changes. Do not substitute a pretty adaptation for the identity lock.

Assign a multi-panel character sheet the `identity` reference role. Never feed a labeled sheet as the start image for animation. Exclude labels, captions, panel dividers, turnaround duplication and sheet layout from finished outputs even when using the sheet for conditioning. A text request for a finished shot does not authorize copying sheet labels.

Derive or select a clean single-shot first frame with the intended camera, crop and pose, using a separately authorized workflow. Assign it `first_frame`, not `motion`. Approve crop, face, proportions, left/right prop ownership, scene contact and absence of sheet artifacts before setting `first_frame_approved:true`. The CLI validates role/approval declarations, not image content. A sheet may still be used as identity conditioning alongside the clean first frame if the exact selected model supports both roles.

Assess source resolution and quality before proposing changes. Check whether face and prop details are genuinely resolved versus blurred, compressed or hallucinated. Upscaling changes pixel count and may invent texture; it cannot recover missing geometry or prove canonical details. Fix geometry/proportion errors at the source/adaptation stage instead of treating an upscale as a repair. Preserve a reviewed identity source separately from any upscaled or generated derivative.

Missing props in one turnaround view do not remove them from the character's established loadout. A specific scene may omit, stow or replace equipment with explicit approval; record that exception and preserve ownership for retained props rather than inserting a spear unconditionally. Treat palette swatches and expression studies in generated adaptations as proposals unless independently approved; generated hex labels are not source color measurements. Keep scene finish references separate from identity authority, and record them in the brief's observed-finish notes rather than mislabeling them as motion evidence.

Choose a quality change only against observed defects and explicit production goals. Compare source versus adaptation first; do not default to higher gloss, generic epic lighting or premium 3D. No generation, upscaling or paid comparison is authorized by this document.
