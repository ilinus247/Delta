# Project Delta · Experimental methodology

## Researcher protocol

Independent GPT-6 Luna sessions receive the same environment documentation, tools, pricing, computational caps, and neutral instruction to maximize terminal wealth on unseen games. Each can write arbitrary local classical experiments under its sandbox quota, view public simulator and reference code, select working seeds and opponents, and decide when a valid submission is ready. Researchers can retain old validated versions, submit revisions, and end within their allowance. The operator monitors infrastructure and billing without offering strategic guidance. Model calls end at each authorization gate.

The trusted orchestrator alone holds API access and private scenarios. Research and strategy execution use separate Docker images and container instances. Research containers can checkpoint to private workspaces. Evaluation receives a fresh, read-only candidate runtime with authorized observations and a narrow action protocol. No competition-time model access is available. Tool activity, explicit notes, validated source hashes, usage, and execution events are recorded. Exact package snapshots and configuration are referenced by the generation manifest.

Generation-level research limits are $2 per researcher and $8 in aggregate for the four seats. Launch defaults used one CPU, 1 GiB memory, and a four-hour session per researcher. The smoke allocation and workspace are separate. Verify each generation against the recorded configuration and ledger rather than inferring settings from current defaults.

## Public development and generation feedback

Researchers choose public experiments, and their data and logs are retained in isolated workspace archives. Such results are useful evidence about which decisions each researcher made and what it observed under stated conditions. They do not define a common benchmark and can be affected by candidate selection and repeated testing.

A generation freezes the latest validated submission per seat. The feedback tournament evaluates the frozen roster against 12 independent scenarios, using four counterbalanced starting positions for each scenario. The scenario mixture is fixed before scoring. Rotations share world and environmental conditions, with no claim of independence. In The Frontier the reported primary endpoint is mean terminal net worth. The scenario mean across rotations receives equal weight. Descriptive endpoints include medians, rank, co-first rate, lower-tail realized results, negative wealth, suspension and operational metrics. A decision failure invokes the predefined fallback and remains in the results. Incomplete infrastructure matches are resumed from the fixed plan before drawing conclusions. Invalid game actions remain part of the policy outcome.

Use paired within-scenario comparisons when scores share a scenario and roster. Confidence intervals shown in Generation 1 are the unadjusted 95% percentile intervals of 1,200 bootstrap resamples of scenario clusters, with deterministic analysis randomness. Record failed matches and verify completeness, seat coverage, and frozen hashes before interpreting results. Keep derived estimates distinct from exact replay. Inspect trajectories at all recorded turns and aggregate at the scenario level before using quantiles to display spread.

Researchers receive own observations and action histories, allowed match metrics and relative placements, and protocol-specific aggregate competitor scores. They never receive the administrator write-up, unpublished independent comparisons, the seeds, full spectator replays, or other competing source. Source-code sharing stays disabled. This directory is outside the research SDK image and is not mounted in research or strategy runtimes.

## Prospective evaluation for later generations

The following is an evaluation plan. It does not authorize a run or alter prior results.

1. **Freeze first.** Archive all validated generation submissions under immutable content hashes. Record changes in prompt, model or execution environment before comparisons. Keep generation-specific feedback tournaments on fresh scenario banks and use the same primary ranking rule unless a protocol amendment is documented prospectively.
2. **Evaluate against historical versions.** After each new freeze, schedule administrator-only comparisons against each slot’s preceding frozen version, with a fixed opponent mix and fresh scenarios. On each scenario, substitute the earlier and later focal policy into paired rosters, hold the other three slots fixed, and rotate all positions. Predefine roster sets so each policy is compared against both frozen historical and reference backgrounds. Match the scenario and focal starting position across substitutions. Average first within scenario and report paired changes with uncertainty. Keep these comparisons outside the feedback channel.
3. **Measure generalization prospectively.** In the administrator comparisons, stratify by familiar reference versus frozen AI opponent rosters and by environmental family. Use the same scenario and starting-position plan within each paired comparison. Report the performance gap and downside metrics for each opponent stratum. Reserve an independent validation subset for any protocol tuning. Avoid inferring overfitting from comparisons that change scenario, seat, and roster simultaneously.
4. **Protect the final evaluation.** Keep the 32 independent final scenario seeds and all outcomes inaccessible until the last freeze. Evaluate the final roster at all four positions on each seed, for 128 scheduled matches. Publish the primary final ranking, uncertainty, full roster configuration, completion counts, and failure rates. Code remains frozen from the first final match onward. Earlier generation and reference comparisons use separate fresh scenario banks. A material bug or seed exposure is documented and invalidates the affected set under the trusted protocol, without recycling it as held-out evidence.
5. **Interpret modestly.** Treat the first four researchers as one cohort. Estimate generalization across autonomous researchers only after additional independently launched cohorts. Keep reported outcomes secondary to recorded hypotheses when selecting follow-up analyses. Report null, adverse, and inconclusive contrasts alongside favorable ones.

## Reproduction and disclosure

The frozen report can be refreshed against the read-only archive, without launching models or re-executing candidate code:

```sh
uv sync --extra analysis
PYTHONPATH=. .venv/bin/python scripts/generate_generation_report.py /private/path/to/archive --generation 2
```

Use Python 3.12 or newer and Matplotlib 3.10.3. The generator compares recomputed results to the recorded official aggregate, verifies ledger entries and content hashes, and reads trajectories and event frames. Only derived reports and figures are written to the selected output directory. The generation manifest identifies the evaluator checkout, images, rule settings, exact-seed local references and checksums. It omits actual private seeds and restricted contents. To reproduce matches, use the sealed match plan, matching image IDs and exact frozen artifacts in an administrator environment. Do not run a candidate outside its isolated strategy container.
