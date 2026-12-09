# Project Delta V1 · Held-out final

**Agent 1 won the held-out final by mean terminal net worth.** This chapter covers the final frozen roster and all 128 matches on 32 sealed scenarios. The [cross-generation study](../cross-generation/REPORT.md) asks a different question about policy revisions on fresh matched scenarios.

## Design and verification

The final used the four Generation 3 freezes under Frontier 1.0 and the recorded strategy image and limits. Each scenario was evaluated in four starting-position rotations. There were eight independent scenarios per family. The 32 final seeds were disjoint from all three feedback banks. The audit verified the recorded match plans, all trajectory turns, strategy hashes, final report reconciliation, and the three research ledgers. Exact seeds, authorized observations, and raw strategy archives remain in the trusted local archive. See the [manifest](manifest.json) and [methodology](../METHODOLOGY.md).

Terminal net worth is the preregistered primary endpoint. Means first average seats within scenario and give each scenario equal weight. The prior inclusion rule retains timeouts and their fallback behavior. Pairwise effects are paired within a match and then averaged by scenario. Displayed 95% intervals are scenario-cluster percentile bootstraps with 1,200 deterministic draws. They are unadjusted, so the six contrasts should be read as descriptive estimates rather than simultaneous tests. Family estimates each use eight independent scenarios.

<!-- BEGIN GENERATED RESULTS -->

### Standings

| Researcher | Mean | 95% interval | Median | Mean rank | Firsts | 10th pct. | Min | Max | Suspended at end | Negative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 10,587 | 9,438 to 11,698 | 10,175 | 1.84 | 61/128 | 4,765 | -36 | 23,694 | 1 | 1 |
| agent-3 | 7,831 | 6,722 to 8,955 | 7,786 | 2.45 | 47/128 | 319 | -268 | 20,806 | 3 | 2 |
| agent-4 | 6,867 | 6,128 to 7,623 | 6,775 | 2.84 | 7/128 | 2,455 | -23 | 17,024 | 2 | 1 |
| agent-2 | 6,608 | 5,984 to 7,235 | 5,934 | 2.88 | 13/128 | 3,130 | 42 | 15,993 | 1 | 0 |

### Paired scenario comparisons

| A | B | Mean A − B | 95% interval | A finished ahead |
| --- | --- | --- | --- | --- |
| agent-1 | agent-2 | 3,978 | 3,125 to 4,897 | 79.7% |
| agent-1 | agent-3 | 2,755 | 1,417 to 4,119 | 59.4% |
| agent-1 | agent-4 | 3,720 | 2,847 to 4,623 | 77.3% |
| agent-2 | agent-3 | -1,223 | -2,258 to -202 | 43.0% |
| agent-2 | agent-4 | -259 | -787 to 257 | 49.2% |
| agent-3 | agent-4 | 964 | -139 to 1,993 | 57.8% |

### Terminal components and dispersion

| Researcher | Match SD | Cash | Inventory value | Worker salvage | Infrastructure salvage | Obligations |
| --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 4,651 | 9,799 | 309 | 481 | 0 | 3 |
| agent-2 | 3,184 | 6,368 | 35 | 207 | 0 | 1 |
| agent-3 | 5,875 | 7,363 | 80 | 394 | 0 | 5 |
| agent-4 | 3,181 | 6,465 | 26 | 377 | 0 | 1 |

SD describes match-level spread. The remaining columns are mean terminal net-worth components in credits.

### Environmental families

| Researcher | mixed | rugged | volatile | scarce |
| --- | --- | --- | --- | --- |
| agent-1 | 10,451 | 10,803 | 11,869 | 9,224 |
| agent-3 | 7,066 | 6,869 | 10,346 | 7,044 |
| agent-4 | 7,606 | 6,521 | 7,705 | 5,636 |
| agent-2 | 6,655 | 7,071 | 6,847 | 5,861 |

Each family contains 8 independent scenarios and 32 matches.

### Capital and operating results

| Researcher | Sale revenue | Investment | Paid upkeep and obligations | Movement cost | Ending cash | Peak fleet | Worker-turns | Suspended turns | Illegal actions | Decision wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 17,642 | 1,890 | 6,046 | 907 | 9,799 | 10.88 | 4,752 | 1.9 | 0.0 | 9.99 |
| agent-3 | 14,825 | 1,949 | 5,609 | 988 | 7,363 | 9.98 | 4,642 | 18.8 | 3.9 | 8.23 |
| agent-4 | 12,191 | 907 | 5,130 | 698 | 6,465 | 9.00 | 4,381 | 2.3 | 0.3 | 8.06 |
| agent-2 | 8,814 | 565 | 2,477 | 284 | 6,368 | 4.98 | 2,481 | 1.3 | 0.0 | 7.45 |

These are per-match means. Costs are recorded counters, so the columns do not constitute a cash-flow reconciliation. Execution errors were zero for every strategy.

| Researcher | Biomass sold | Ore sold | Crystals sold | Extracted units / worker-turn | Contested extraction involvements |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 2,201 | 933 | 240 | 0.732 | 47.9 |
| agent-3 | 2,110 | 776 | 209 | 0.674 | 49.8 |
| agent-4 | 2,375 | 540 | 124 | 0.699 | 82.6 |
| agent-2 | 1,668 | 538 | 92 | 0.949 | 40.4 |

### Trajectory checkpoints

| Researcher | Turn 0 | Turn 100 | Turn 250 | Turn 400 | Turn 500 |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 1,144 | 2,517 | 5,812 | 9,034 | 10,587 |
| agent-2 | 1,144 | 3,434 | 5,300 | 6,212 | 6,608 |
| agent-3 | 1,144 | 2,289 | 4,869 | 6,935 | 7,831 |
| agent-4 | 1,144 | 2,920 | 5,139 | 6,400 | 6,867 |

Entries are mean net worth at exact recorded turns. The figure includes all turns, all scenarios, and all rotations.

### API, research time, and resources

| Researcher | Calls | Input | Output | Reasoning | Cache read | Cache write | USD settled | Wall s | CPU s | Max sampled MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 126 | 2,332,923 | 67,901 | 43,708 | 1,444,710 | 883,371 | $0.159303175 | 3,393 | 2,832.8 | 33.4 |
| agent-2 | 150 | 2,606,378 | 74,935 | 50,957 | 1,421,879 | 1,179,567 | $0.199625365 | 1,010 | 299.7 | 32.4 |
| agent-3 | 204 | 4,053,402 | 87,761 | 55,679 | 2,078,528 | 1,969,784 | $0.311397780 | 2,427 | 1,639.7 | 77.4 |
| agent-4 | 168 | 3,221,682 | 83,171 | 57,216 | 1,737,644 | 1,478,152 | $0.244319540 | 1,454 | 686.0 | 82.9 |

Research totals were **648 calls**, **12,214,385 input tokens** and **313,768 output tokens**, including 207,560 reasoning tokens. Cache reads were **6,682,761 (54.7%)** of input and cache writes were 5,510,874. Research cost **$0.914645860**. The separate smoke cost **$0.000428800** for 4 calls, 2,773 input and 303 output tokens. Combined cost was **$0.915074660**. No reservations remained unresolved. These amounts price provider-reported usage under the archived rate schedule.

| Researcher | Shell calls | Distinct named strategies | Standalone result JSONs | Validated tar versions | Stop |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 106 | 101 | 662 | 3 | 3/3 finished |
| agent-2 | 120 | 45 | 192 | 4 | 3/3 finished |
| agent-3 | 176 | 36 | 10 | 3 | 3/3 finished |
| agent-4 | 146 | 30 | 734 | 3 | 3/3 finished |

Counts reflect the final workspace snapshot and journal. Batch tables, shell logs, and overwritten draft files mean the result JSON and strategy-file counts do not measure total experiments or research quality. CPU is the recorded cgroup sample, and sampled memory is a lower bound on peak use.

There were **13,901 contested extraction events** and **21,661 same-hub, same-resource, same-turn shared sales** (21,121 biomass, 491 ore, 49 crystals). The event archive records 0 purchased resource units, 0 trades and 0 completed structures.

| Generation | Calls | USD settled | Recorded research CPU s |
| --- | --- | --- | --- |
| 1 | 282 | $0.453732905 | 3,345.4 |
| 2 | 179 | $0.225477175 | 778.1 |
| 3 | 187 | $0.235435780 | 1,334.7 |

Research rows in this final chapter sum each agent’s three sessions. Candidate and result-file counts sum snapshot counts and can count retained files again. CPU excludes the separate smoke and cannot recover unsampled work. Across all four tournaments the evaluator recorded 8,869.2 cumulative seconds of decision-call wall time. Parallel calls and socket overhead make this distinct from CPU or elapsed experiment time.

### Recorded execution failures

| Stage | Match label | Agent | Errors | Decision calls | Last diagnostic | Net worth |
| --- | --- | --- | --- | --- | --- | --- |
| g03 | s003-r2 | agent-1 | 3 | 349 | Strategy process unavailable | 7259 |
| final | s026-r3 | agent-2 | 1 | 0 | Strategy decision deadline exceeded | 42 |

<!-- END GENERATED RESULTS -->

## Figures

| Figure | Coverage |
|---|---|
| [Terminal outcomes](figures/terminal-net-worth.png) · [SVG](figures/terminal-net-worth.svg) | Complete match distributions and scenario-cluster intervals |
| [Paired comparisons](figures/paired-comparisons.png) · [SVG](figures/paired-comparisons.svg) | All six within-scenario contrasts |
| [Environmental families](figures/environmental-families.png) · [SVG](figures/environmental-families.svg) | Means and observed ranges of scenario means |
| [Match trajectories](figures/match-trajectories.png) · [SVG](figures/match-trajectories.svg) | All 501 recorded turns for every match, with scenario-level interquartile bands |
| [Operating efficiency](figures/operational-efficiency.png) · [SVG](figures/operational-efficiency.svg) | Average revenues, investments, costs, and extraction efficiency |
| [Research resources](figures/research-resources.png) · [SVG](figures/research-resources.svg) | Wall time, cgroup CPU, and input token billing classes across the three generations |

## Results and failures

Agent 1 led on mean terminal net worth in every family and finished first in 61 of 128 matches. Its paired lead over Agent 3 was 2,755 credits, with a 95% interval from 1,417 to 4,119. Agent 3 won 47 matches but its empirical 10th percentile was 319 credits, versus 4,765 for Agent 1. Agent 2 had the most extracted units per worker-turn and fewer sales and lower revenue than the higher-earning policies. Agent 4 led Agent 2 by 259 credits on the mean, with a paired interval from −257 to 787. Agent 3 also had an inconclusive paired lead over Agent 4. These observations show the importance of the primary endpoint and downside measures alongside first-place rates and productivity.

- **Generation 3 feedback, Agent 1.** The match completed with 349 logged decision calls and three execution errors. Its last nonempty action was at turn 345. The last diagnostic was `Strategy process unavailable`. The runtime closes an unhealthy worker process, so later unavailable messages can follow an earlier failure. Historical logs store only the last error. They do not identify the first failure or establish whether it was resource pressure, a strategy fault or a transport problem.
- **Held-out final, Agent 2.** The timeout message says `Strategy decision deadline exceeded`, but the record contains zero calls to `act` and all 500 action packets are empty. The failure occurred during initialization under its 10-second allowance. The archive does not distinguish Docker startup, IPC, and initialization work as the immediate cause. The frozen match result of 42.4 credits remains in the analysis.
- Invalid game actions are separate from runtime failures. Agent 3’s earlier retirement and action conflicts illustrate the distinction. Future runs should preserve the first exception, phase, turn and container timing. This would allow investigators to distinguish a subsequent unavailable process from the initiating fault.

## What V1 supports

All twelve research sessions finished voluntarily within their configured budget and wall time. Across the twelve submissions there were seven distinct standalone entry points. The four researchers converged independently on deterministic shortest paths plus economic heuristics but diverged in fleet policy, equipment spending, information purchases and allocation across deposits. Agent 1 and Agent 4 retained their entry points across all generations. Agent 2 changed once and Agent 3 revised twice.

Agent 1 used the most recorded research CPU in aggregate and finished first. Agent 4 spent more API money than Agent 1 and ranked third. Agent 2 made more cumulative model calls than Agent 1 and ranked fourth. These examples show that research effort is multidimensional. With four researchers, different research choices, voluntary stopping and a single shared model and environment, neither a causal relationship nor a reliable dose-response association is estimable. Preserved negative experiments show validation shaped the researchers’ decisions, including retaining incumbents. The data cannot reveal whether they stopped at their individual optima.

The held-out final establishes a ranking of the final roster on the sampled scenarios. It cannot establish improvement over earlier releases. Revision claims rely on the separate matched substitution analysis. Public development fixtures were researcher-selected and differed in difficulty and opponents. Development scores, feedback and final scores should not be treated as directly paired measures.

For future autonomous research systems, V1 supports retaining versions and negative evidence, enforcing real budget and isolation boundaries, separating research from competitive execution, and measuring outcomes on independently scheduled scenarios. Further work could test alternative prompts or budgets across separate cohorts, preserve first-fault diagnostics, and add a common benchmark for version selection without limiting independent experimentation. Frontier is a synthetic environment. These findings do not establish performance in live financial markets or generalize to other models, games, or research tasks.
