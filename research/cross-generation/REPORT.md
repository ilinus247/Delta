# Project Delta V1 · Cross-generation comparison

This study tests whether Agent 2’s occupancy change and Agent 3’s successive revisions improve their terminal net worth under matched conditions. It does not reuse feedback or held-out final scenarios.

## Prospective design

- **Focal substitutions.** Compare Agent 2 G1 versus G2 and Agent 3 G1 versus G2 and G2 versus G3. Agent 3 G1 versus G3 is exploratory. Each focal agent faces the three other agents’ G3 policies in every comparison. The fixed roster slots and paired random streams are identical across a focal contrast, while the policies may interact differently as play unfolds.
- **Deduplication.** Inspect the twelve verified frozen submissions. They use seven distinct byte-identical entry-point classes. The reviewed V1 modules import only the standard library and use no bundle files. Evaluate minimal copies containing the exact frozen entry-point bytes. Original bundles remain preserved. Agent 2 G3 duplicates G2, and Agents 1 and 4 are unchanged across generations. A duplicate focal variant does not add a treatment.
- **Scenario plan.** Seal 16 fresh OS-random seeds, disjoint from every executed feedback and final seed, with four scenarios per family. Each seed runs every treatment at all four seats. The five treatments yield 320 matches. Match results and trajectories are stored in a new local archive. The system keeps the same game engine, strategy image and limits. Every strategy runs in its own container.
- **Analysis.** The primary outcome is the later minus earlier terminal wealth. Compute differences within scenario and rotation and then average the rotations before any inference. Report the mean, scenario win counts, negative outcomes in the archive, and mean rank change. Use 20,000 deterministic bootstrap resamples for 95% cluster intervals and a Bonferroni-adjusted interval for the three primary contrasts. Call improvement supported only when the adjusted lower bound is above zero. An interval crossing zero is inconclusive. Retain failures under the standard fallback. Report the exploratory endpoint without an adjustment-based conclusion.

<!-- BEGIN GENERATED RESULTS -->

The full matched evaluation is pending. The terminal runner will populate this section after all 320 scheduled matches pass verification. Public development comparisons and the held-out ranking provide context for the hypotheses. Substitutions on fresh matched scenarios are needed to estimate the version effects.

<!-- END GENERATED RESULTS -->

## Scope

The point estimates apply to these fixed frozen opponents and sampled scenarios. Even an adjusted positive result does not identify which line of code caused the difference when a revision changes multiple components. Two variants that share the same bytes provide one implementation, so the study cannot infer separate effects for a generation label alone.
