# Evidence and analysis record

## Question

For three selected repaired Walker2d policies, did supplying the reward editor with earlier repair information reduce the return of the targeted fault when training for commanded speed? A policy that cannot support an assessment of the old fault must remain visible among task failures.

## Materials

The twelve arms come from two archived endpoint panels. The flight case was completed first. Later work used separate case-specific training schedules for rapid short steps and persistent toe support. Each comparison is matched within its own case. All twelve score files and each of their 20 assigned starts are retained. The historical pilot and replication records inform selection only. Earlier development failures were never substituted into the endpoint sets.

## Scope of this work

The new work is a retrospective score analysis, an evidence check and manuscript preparation. The original experiments were conducted outside the AutoConference writer. We did not load policy weights, query the reward editor, call a simulator, regenerate contact data, run new optimization or evaluate Humanoid in the present analysis. The audit does not attest to unobserved steps of the original runs. Checkpoint and trajectory identifiers describe the archive, and only supplied files can be rehashed here.

## Findings

The two calculation paths agree on the 240 trial records and all 12 arm decisions. There were 214 valid walks, 9 early terminations, 17 other invalid walks and 154 joint successes. We found no original fault among valid walks. Toe-C was unassessable. Among the nine edited arms, eight passed the combined rule. The unchanged arms retained their original repairs but failed the speed requirement. The two history formats produced the same reward coefficients and trajectory hashes in every case. No conclusion about equivalence, fresh training seeds or prevention of recurrence follows from the absence of observed target events.

## Diagnostic review

Flight-H and Flight-F shared one completed start with more than 10% unsupported time and a failed symmetry check. We kept the original missing target label. Toe-F raised the rapid-step warning on all valid starts. Rapid-F exceeded the separate flight warning on all valid starts. These checks describe the consequences of the original scoring convention without changing it.
