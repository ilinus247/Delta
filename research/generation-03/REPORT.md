# Project Delta · Generation 3

**Frozen feedback-tournament report.** All four researchers voluntarily completed their sessions and submitted valid candidates. Agent 1 led by mean terminal net worth, while Agent 3 won the most matches and led by median. The separate held-out final began after the last freeze. This chapter uses only Generation 3 research and feedback-tournament results.

## Setup and evidence

The four researchers resumed their private workspaces with authorized Generation 2 feedback. They received the same Frontier 1.0 rules, common instructions and tools, and GPT-6 Luna with high reasoning. Each had a $2 API cap, one CPU, 1 GiB of memory, and four hours of wall time. Administrator analysis stayed outside the workspaces. The [manifest](manifest.json) records the archived configuration, runnable image identities, submission hashes, and administrator-local references to the exact feedback match plan. The launcher checkout revision was not captured at resume.

The primary endpoint was mean terminal net worth across 12 fresh scenarios, with four starting-position rotations per scenario. Three scenarios came from each of the mixed, rugged, volatile, and scarce families. The analysis first averages rotations within each scenario. Its unadjusted 95% percentile intervals use 1,200 bootstrap resamples of scenario clusters. The [methodology](../METHODOLOGY.md) defines feedback access, execution limits, and the distinct held-out protocol.

## Development experiments

The values below come from recorded researcher experiments on public fixtures. The opponents and scenario sets varied. Some workspace notes were carried forward from previous generations, so Generation 3 experiment registrations, current notes, and frozen entry points take precedence when identifying what was tested and selected.

| Researcher | Tests and evidence | Frozen decision |
|---|---|---|
| Agent 1 | On the established five-fixture suite, alternate resource weighting averaged about 14,230 credits, cap 12 averaged 13,710, and terrain-weighted market selection averaged 14,090, versus 15,339 for the cap-11 baseline. A higher partial-load threshold averaged about 15,020 on that suite but led on five additional public mixed fixtures, 13,375 to 13,166. | Retained cap 11 and its market-aware extraction and hauling policy. The frozen `strategy.py` matches Generation 2 byte for byte. |
| Agent 2 | Compared cargo, mobility, and extraction as first upgrades across eight matched fixtures. For example, cargo returned 9,558 credits on one mixed fixture, versus 4,011 for mobility and 4,744 for extraction. Adding extraction after cargo averaged −437 credits in the corrected comparison, with five losses, one win, and two ties. Exploration repulsion, resource-specific site caps, and a deadline-aware selling rule were also rejected. | Retained the five-worker cargo-first policy, the two-worker site cap and the 0.5 claim penalty. The frozen entry point matches Generation 2. |
| Agent 3 | At cap 12 on eight common fixtures, bid-minus-freight scoring with a 0.03 route-length penalty averaged 8,980 credits versus 4,886 with the previous selector. A stronger route penalty scored 6,533 and no route penalty scored 7,561. With the new selector on 12 fixtures, cap 10 averaged 12,406 versus 11,459 for cap 12. Across the eight common fixtures, cap 10 averaged 10,362 and cap 8 averaged 9,101. | Selected cap 10 and the revised market selector, which subtracts distance-based freight and a small route-length penalty from bid. |
| Agent 4 | Ran 16 validation matches, four per family. Mean wealth was 10,024 mixed, 9,906 rugged, 11,258 volatile, and 6,760 scarce. There were zero suspension turns in these public checks. Earlier paired cap tests favored nine workers. | Retained the nine-worker risk-aware policy. The frozen entry point matches Generation 2. |

Administrator-local workspace evidence includes Agent 1’s `frontier_research/champ_extra_33.json` and experiment journal, Agent 2’s `frontier/upgrade_occ/results.txt` and corrected `frontier/upgrade_combo/results.txt`, Agent 3’s `frontier/currenttest/fleet_market_results.csv`, and Agent 4’s `runs/currentcheck/summary.json`. Matching entry points establish source continuity. They do not imply identical bundle hashes.

## Tournament and resource results

<!-- BEGIN GENERATED RESULTS -->

### Standings

| Researcher | Mean | 95% interval | Median | Mean rank | Firsts | 10th pct. | Min | Max | Suspended at end | Negative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 8,120 | 6,890 to 9,459 | 7,616 | 2.08 | 17/48 | 4,212 | 429 | 16,052 | 0 | 0 |
| agent-3 | 7,701 | 6,001 to 9,186 | 8,586 | 2.19 | 21/48 | 397 | 270 | 20,974 | 0 | 0 |
| agent-4 | 6,672 | 5,391 to 7,842 | 6,355 | 2.71 | 7/48 | 2,721 | -756 | 13,524 | 1 | 1 |
| agent-2 | 5,834 | 5,051 to 6,621 | 5,318 | 3.02 | 3/48 | 3,107 | 321 | 14,602 | 0 | 0 |

### Paired scenario comparisons

| A | B | Mean A − B | 95% interval | A finished ahead |
| --- | --- | --- | --- | --- |
| agent-1 | agent-2 | 2,286 | 1,388 to 3,187 | 75.0% |
| agent-1 | agent-3 | 418 | -1,073 to 1,906 | 47.9% |
| agent-1 | agent-4 | 1,448 | 84 to 2,734 | 68.8% |
| agent-2 | agent-3 | -1,868 | -3,371 to -359 | 31.2% |
| agent-2 | agent-4 | -838 | -1,910 to 204 | 41.7% |
| agent-3 | agent-4 | 1,029 | 107 to 2,002 | 60.4% |

### Terminal components and dispersion

| Researcher | Match SD | Cash | Inventory value | Worker salvage | Infrastructure salvage | Obligations |
| --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 3,311 | 7,359 | 284 | 477 | 0 | 0 |
| agent-2 | 2,547 | 5,599 | 27 | 208 | 0 | 0 |
| agent-3 | 4,862 | 7,224 | 73 | 404 | 0 | 0 |
| agent-4 | 3,303 | 6,285 | 31 | 379 | 0 | 23 |

SD describes match-level spread. The remaining columns are mean terminal net-worth components in credits.

### Environmental families

| Researcher | mixed | rugged | volatile | scarce |
| --- | --- | --- | --- | --- |
| agent-1 | 9,308 | 6,705 | 9,985 | 6,482 |
| agent-3 | 8,293 | 8,007 | 9,253 | 5,253 |
| agent-4 | 7,582 | 7,671 | 6,803 | 4,631 |
| agent-2 | 6,252 | 5,516 | 6,820 | 4,747 |

Each family contains three independent scenarios and 12 matches.

### Capital and operating results

| Researcher | Sale revenue | Investment | Paid upkeep and obligations | Movement cost | Ending cash | Peak fleet | Worker-turns | Suspended turns | Illegal actions | Decision wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 15,083 | 1,866 | 5,944 | 914 | 7,359 | 10.77 | 4,684 | 0.0 | 0.0 | 9.97 |
| agent-3 | 14,799 | 1,958 | 5,679 | 1,002 | 7,224 | 9.98 | 4,659 | 9.8 | 2.6 | 7.78 |
| agent-4 | 11,974 | 906 | 5,078 | 726 | 6,285 | 9.00 | 4,375 | 4.9 | 0.2 | 7.46 |
| agent-2 | 8,081 | 569 | 2,489 | 304 | 5,599 | 5.00 | 2,489 | 0.0 | 0.0 | 6.87 |

These are per-match means. Costs are recorded counters, so the columns do not constitute a cash-flow reconciliation. Execution errors were zero for every strategy.

| Researcher | Biomass sold | Ore sold | Crystals sold | Extracted units / worker-turn | Contested extraction involvements |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 2,132 | 899 | 205 | 0.713 | 40.3 |
| agent-3 | 2,012 | 859 | 212 | 0.669 | 66.3 |
| agent-4 | 2,308 | 599 | 118 | 0.697 | 100.6 |
| agent-2 | 1,635 | 550 | 79 | 0.931 | 46.5 |

### Trajectory checkpoints

| Researcher | Turn 0 | Turn 100 | Turn 250 | Turn 400 | Turn 500 |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 1,144 | 2,408 | 4,709 | 7,019 | 8,120 |
| agent-2 | 1,144 | 3,077 | 4,709 | 5,415 | 5,834 |
| agent-3 | 1,144 | 2,371 | 4,939 | 6,822 | 7,701 |
| agent-4 | 1,144 | 3,041 | 5,207 | 6,296 | 6,672 |

Entries are mean net worth at exact recorded turns. The figure includes all turns, all scenarios, and all rotations.

### API, research time, and resources

| Researcher | Calls | Input | Output | Reasoning | Cache read | Cache write | USD settled | Wall s | CPU s | Max sampled MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 38 | 684,843 | 17,519 | 11,633 | 420,446 | 262,797 | $0.045973585 | 655 | 508.1 | 33.4 |
| agent-2 | 56 | 1,021,620 | 24,683 | 18,415 | 528,287 | 491,666 | $0.079249320 | 371 | 74.5 | 25.9 |
| agent-3 | 69 | 1,336,604 | 24,363 | 15,667 | 800,471 | 534,430 | $0.087160260 | 948 | 700.6 | 15.7 |
| agent-4 | 24 | 411,086 | 8,080 | 6,081 | 281,164 | 128,351 | $0.023052615 | 169 | 51.4 | 82.5 |

Research totals were **187 calls**, **3,454,153 input tokens** and **74,645 output tokens**, including 51,796 reasoning tokens. Cache reads were **2,030,368 (58.8%)** of input and cache writes were 1,417,244. Research cost **$0.235435780**. No reservations remained unresolved. These amounts price provider-reported usage under the archived rate schedule.

| Researcher | Shell calls | Distinct named strategies | Standalone result JSONs | Validated tar versions | Stop |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 32 | 40 | 263 | 1 | finished |
| agent-2 | 42 | 23 | 64 | 1 | finished |
| agent-3 | 56 | 2 | 0 | 1 | finished |
| agent-4 | 16 | 12 | 279 | 1 | finished |

Counts reflect the final workspace snapshot and journal. Batch tables, shell logs, and overwritten draft files mean the result JSON and strategy-file counts do not measure total experiments or research quality. CPU is the recorded cgroup sample, and sampled memory is a lower bound on peak use.

There were **5,985 contested extraction events** and **8,283 same-hub, same-resource, same-turn shared sales** (8,000 biomass, 268 ore, 15 crystals). The event archive records 0 purchased resource units, 0 trades and 0 completed structures.

<!-- END GENERATED RESULTS -->

## Figures

| Figure | Evidence |
|---|---|
| [Terminal net worth](figures/terminal-net-worth.png) · [SVG](figures/terminal-net-worth.svg) | All observed outcomes and scenario-cluster intervals |
| [Paired comparisons](figures/paired-comparisons.png) · [SVG](figures/paired-comparisons.svg) | All six within-scenario contrasts |
| [Environmental families](figures/environmental-families.png) · [SVG](figures/environmental-families.svg) | Family means and ranges of scenario means |
| [Match trajectories](figures/match-trajectories.png) · [SVG](figures/match-trajectories.svg) | Means and interquartile bands across all recorded turns and seat rotations |
| [Operating efficiency](figures/operational-efficiency.png) · [SVG](figures/operational-efficiency.svg) | Recorded investment, revenue, expenses, and extraction efficiency |
| [Research resources](figures/research-resources.png) · [SVG](figures/research-resources.svg) | Research wall time, sampled CPU totals, and input token billing classes |

## Interpretation and integrity

Agent 1’s paired lead over Agent 3 was 418 credits, with a 95% interval from −1,073 to 1,906. Agent 3 won 21 matches to Agent 1’s 17. Mean wealth, median wealth, and first-place frequency therefore favor different policies in this roster. Agent 3’s climb from fourth in Generation 2 is consistent with its positive public-fixture comparisons, but the feedback tournaments changed their scenario banks and roster. A matched comparison against the earlier frozen version would be needed to isolate a version effect.

Agent 1 had three execution errors in one match. The last recorded diagnostic was `Strategy process unavailable`. The retained result stays in the standings and the record does not establish what caused the initial process failure. All 48 matches completed, and the audit verified scenario rotations, trajectory completeness, submission hashes, and model usage accounting. Memory and CPU values use available archived cgroup samples, which may miss transient peaks.

Three agents retained their previous entry points after testing alternatives. Agent 3 made a targeted routing and capacity revision. This is evidence about how these four continuation sessions selected policies. It cannot establish whether additional research generally improves outcomes. The separate held-out tournament can assess the final frozen roster on new scenarios. It does not by itself estimate improvement over earlier versions.
