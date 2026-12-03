# Reference forensics before model routing

Inspect the actual supplied image at full resolution and relevant crops before choosing a production route. Do not replace this with generic cinematic/epic/glossy 3D assumptions. This CLI does not inspect images; the human or agent performs this step separately.

Examine geometry and silhouette; material roughness, worn edges and specular highlight shape; lighting direction, softness and contact/cast shadows; atmosphere and dust; texture scale; framing, likely lens/depth characteristics; anatomy and prop ownership; and visible motion blur. Note uncertainty, compression and occlusion rather than inventing hidden detail.

Keep three evidence levels separate in optional `reference_forensics` fields:

- `observed_finish`: visible, grounded observations and constraints for conditioning.
- `production_family_hypothesis`: a labeled hypothesis such as CGI-like finish or hybrid compositing, never a proven generator identity.
- `exact_model_provenance`: only cite original metadata or reliable creator disclosure actually checked. If unavailable, write unknown or omit. A chosen output model is not proof of the source model.

A described reference may call for restrained desaturated teal/gray, worn bronze/gunmetal, a curved hovering chariot, plausible cast shadow and dust over pale stone, atmospheric monumental architecture, a stylized armored teal figure, a wind-blown cape and a wide side view with ground/background blur. These are conditioning observations to verify against the actual supplied frame, not bundled assets or a claim that a particular generator made it. CGI-like is a finish description, not a license to assume generic glossy 3D.

Use observations to shortlist compatible candidate models and required reference-conditioning capabilities. Check installed schemas, original metadata and creator disclosures where available. Only run bounded comparisons after explicit spend authorization and a verified quote; do not claim that visual detail alone identifies an exact model. Do not automatically select or switch the model in this compiler. A single still, even with blur, cannot validate motion cadence, trajectory or timing.
