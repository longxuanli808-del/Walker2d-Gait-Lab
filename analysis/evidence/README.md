# Walker2d reward edits | supporting evidence

These files document how the 12 study endpoints were produced. They support inspection of the methods and should accompany the scored trial records and independent calculation. The training snapshots depend on archived checkpoints, directory layouts and runtime checks. Running these snapshots as a stand-alone training project is outside the scope of this bundle.

## Records

- `assignments.csv` maps the anonymized evaluation labels to each case and arm. It gives the fixed training seed, reset block, endpoint budget, evaluation gain, selected edit and archival hashes. Gains apply only to normalized command deviations during evaluation.
- `editor-requests.json` preserves all nine prompts, replies and prompt digests. Private session identifiers have been omitted. Each edited arm used a separate Codex request. The archive does not give an exact model version, temperature or token count. U had no editor. C includes current reward code and feedback. H and F append the same repair account in prose or under headings. The current-only prompt is a prefix of both. H and F agree word for word after removing the headings and normalizing whitespace in the appended history.
- `run-records.json` retains the original endpoint verification fields, selected training fields and checkpoint hashes. The flight archive has only training summaries and verification records. Original weights, simulator traces, full training logs and machine details are omitted. Digests of omitted files serve as references.
- `development.csv` is the archived nine-row development comparison. The selected repairs use seeds 710002, 840001 and 830002. The development screen changed after inspection of gait failures. A single training seed per selected case limits inference. The endpoint tests used fresh matched initial states.

## Code map

- `common/` contains shared initialization, mirrored policy, command schedule, vector environments and checkpoint identifiers. The Rapid source combines an 8M-step policy with 4M repair steps. Toe and Flight start the adaptation from 8M-step repairs.
- `paired/` contains the Rapid and Toe protocols and training sources. `flight/` contains the earlier Flight protocol and training sources. Only its four Flight arms enter the final comparison. Each folder's `velocity.py` describes the adapter and evaluation gain. The two protocols document the original runs. Their operational details refer to those runs.
- `score/` contains the frozen measurement code. Read `detector.py` and `rules.json` with `measures.py` and `stride.py` for the updated validity tests. `heel.py` defines toe support. `common/speed_task.py` defines the speed windows. The evaluation process used the version of `gait_reward.py` found under `flight/`. The `assess.py` files show gain application and blinded rescoring. Each has one local absolute directory replaced with a placeholder in the entry guard.
- `manifest.csv` lists hashes of the distributed files excluding itself. The development table, protocols and source snapshots apart from the two guard substitutions preserve their archived bytes. The metadata tables are extracts.

The snapshot versions were checked against the archived protocol manifests and evaluator hash lists. No model training or trajectory replay was performed to assemble this bundle.
