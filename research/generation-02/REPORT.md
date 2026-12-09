# Project Delta · Generation 2

**Frozen report.** Four GPT-6 Luna researchers resumed their private workspaces with Generation 1 feedback. All finished voluntarily, four submissions were frozen, and the feedback tournament completed all 48 matches. Agent 1 retained the lead. Generation 3 remained unstarted at the authorization gate.

## Setup and evidence

Generation 2 reused Frontier 1.0, the archived Docker images and configuration, and the same common research instructions and sandbox tools. Each researcher had a $2 API cap, one CPU, 1 GiB memory and four hours of wall allowance. The model used high reasoning. Researchers could consult their own observations and permitted Generation 1 statistics, run public development scenarios and submit revisions. They did not receive the administrator’s Generation 1 report or their opponents’ source code.

The primary endpoint was mean terminal net worth. The tournament used 12 fresh scenarios, with three in each of the mixed, rugged, volatile and scarce families. Four rotations put every policy in every starting seat for each scenario. Means and paired differences average rotations within scenario first. The unadjusted 95% percentile intervals resample the 12 scenario clusters 1,200 times. These are within-generation comparisons. The execution configuration, submission hashes, and local references to the exact executed scenario plan are in the [manifest](manifest.json). The held-out final bank was not opened for this report. The complete protocol is described in [Methodology](../METHODOLOGY.md).

## Development experiments

Development evidence below comes from the researchers’ archived notes and result artifacts, checked against the frozen entry points. Values are game credits. Each comparison is scoped to its chosen public test scenarios and opponents.

| Researcher | Intervention | Recorded public-fixture result and decision |
|---|---|---|
| Agent 1 | Force endgame liquidation | Differences of +27, −107, −136 and −72 on four fixtures. A further check yielded −40. Rejected. |
| Agent 1 | Upgrade initial workers to extraction level 2 | Differences of −639, −7,616, +946 and −650 on four fixtures. Rejected. |
| Agent 1 | Avoid opponent-adjacent deposits more strongly | Fewer contested extractions, but losses of 198, 1,809, 1,572 and 712 across four fixtures. Rejected. |
| Agent 2 | Reduce occupied-site penalty from 1.15 to 0.5 at a two-worker cap | Mean +214 and 8/14 wins against adaptive, diversified and crystals references. Mean +627 and 5/7 wins on a second lineup of greedy, expansion and ore references. Selected. The first suite included large favorable outliers. |
| Agent 2 | Change the penalty further or allow a third worker | Against the selected policy, penalty 0.75 averaged −166, zero averaged −537, and a true three-worker cap averaged −244, each over 14 pairs. Rejected. An early experiment labelled `cap3` only changed the penalty. The corrected cap test was logged separately. |
| Agent 3 | Remove proximity-triggered expansion from cap 12 to cap 14 | Fixed cap 12 averaged approximately +527 over the dynamic rule on six saved pairs using rounded outcomes. It won two, tied two and lost two. Selected after review of downside and prior feedback. |
| Agent 4 | Upgrade one extractor | Mean −192.3, five wins out of ten paired mixed scenarios. Rejected. |
| Agent 4 | Route-cost scoring | Mean −829.8, four wins out of ten paired mixed scenarios. Rejected. |
| Agent 4 | Purchase intelligence on stale quotes | Mean −758.6, two wins out of ten paired mixed scenarios. Rejected. |

- **Agent 1** retained market-aware routing, extraction upgrades, saturation memory, and the cap-11 fleet. Two revalidation runs finished first at 19,628 and 10,664 credits with zero execution errors. The frozen entry point was byte-identical to Generation 1. Its bundle hash changed because the archive contents differed. Evidence is in `frontier_research/current_generation.md` and `frontier_research/current_generation_results.json`.
- **Agent 2** changed the occupancy-scoring coefficient while retaining the weighted routing, cargo and intelligence choices, five-worker fleet, and two-worker site limit. Evidence is in `frontier/occupancy_policy/RESEARCH.md`, its paired outputs, and the corrected `frontier/cap3_true/` sweep.
- **Agent 3** retained its extraction and hauling policy and removed conditional expansion past 12. In a development replay of the selected source it recorded 21,697.05 credits, 5,500 worker-turns, one suspended turn and one invalid action. Evidence is in `frontier/captests/cap12-review.md` and its paired run outputs.
- **Agent 4** reselected its risk-aware nine-worker policy with no equipment upgrades. The complete frozen bundle hash matches Generation 1. Evidence is in `research.md` and `runs/paired_summary.txt`.

## Tournament and resource results

<!-- BEGIN GENERATED RESULTS -->

### Standings

| Researcher | Mean | 95% interval | Median | Mean rank | Firsts | 10th pct. | Min | Max | Suspended at end | Negative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 10,524 | 8,420 to 13,034 | 10,316 | 1.69 | 28/48 | 4,199 | -32 | 25,635 | 2 | 1 |
| agent-4 | 7,624 | 6,918 to 8,410 | 7,577 | 2.44 | 8/48 | 4,042 | 1,563 | 14,452 | 0 | 0 |
| agent-2 | 6,700 | 5,360 to 7,981 | 6,445 | 2.79 | 3/48 | 2,850 | 1,112 | 14,164 | 0 | 0 |
| agent-3 | 5,225 | 3,959 to 6,632 | 3,865 | 3.08 | 9/48 | 250 | -171 | 17,500 | 2 | 2 |

### Paired scenario comparisons

| A | B | Mean A − B | 95% interval | A finished ahead |
| --- | --- | --- | --- | --- |
| agent-1 | agent-2 | 3,825 | 2,057 to 5,773 | 83.3% |
| agent-1 | agent-3 | 5,299 | 3,214 to 7,663 | 75.0% |
| agent-1 | agent-4 | 2,901 | 1,095 to 4,867 | 72.9% |
| agent-2 | agent-3 | 1,475 | 477 to 2,324 | 64.6% |
| agent-2 | agent-4 | -924 | -1,939 to 95 | 39.6% |
| agent-3 | agent-4 | -2,399 | -3,735 to -1,071 | 31.2% |

### Terminal components and dispersion

| Researcher | Match SD | Cash | Inventory value | Worker salvage | Infrastructure salvage | Obligations |
| --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 5,186 | 9,625 | 436 | 476 | 0 | 13 |
| agent-2 | 2,996 | 6,454 | 40 | 206 | 0 | 0 |
| agent-3 | 4,945 | 4,753 | 53 | 429 | 0 | 10 |
| agent-4 | 2,809 | 7,211 | 32 | 381 | 0 | 0 |

SD describes match-level spread. The remaining columns are mean terminal net-worth components in credits.

### Environmental families

| Researcher | mixed | rugged | volatile | scarce |
| --- | --- | --- | --- | --- |
| agent-1 | 14,352 | 8,464 | 10,111 | 9,171 |
| agent-4 | 9,507 | 7,007 | 7,432 | 6,548 |
| agent-2 | 7,977 | 7,262 | 7,751 | 3,808 |
| agent-3 | 5,445 | 6,980 | 5,815 | 2,660 |

Each family contains three independent scenarios and 12 matches.

### Capital and operating results

| Researcher | Sale revenue | Investment | Paid upkeep and obligations | Movement cost | Ending cash | Peak fleet | Worker-turns | Suspended turns | Illegal actions | Decision wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 17,303 | 1,866 | 5,908 | 904 | 9,625 | 10.77 | 4,693 | 6.1 | 0.1 | 9.90 |
| agent-4 | 12,983 | 900 | 5,157 | 715 | 7,211 | 9.00 | 4,403 | 0.0 | 0.0 | 7.45 |
| agent-2 | 8,929 | 579 | 2,489 | 288 | 6,454 | 5.00 | 2,489 | 0.0 | 0.0 | 6.93 |
| agent-3 | 13,934 | 2,440 | 6,740 | 1,144 | 4,753 | 11.58 | 5,130 | 28.1 | 6.5 | 7.69 |

These are per-match means. Costs are recorded counters, so the columns do not constitute a cash-flow reconciliation. Execution errors were zero for every strategy.

| Researcher | Biomass sold | Ore sold | Crystals sold | Extracted units / worker-turn | Contested extraction involvements |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 2,097 | 886 | 266 | 0.714 | 46.2 |
| agent-4 | 2,390 | 562 | 154 | 0.710 | 85.4 |
| agent-2 | 1,751 | 497 | 108 | 0.969 | 44.5 |
| agent-3 | 2,227 | 817 | 187 | 0.639 | 44.7 |

### Trajectory checkpoints

| Researcher | Turn 0 | Turn 100 | Turn 250 | Turn 400 | Turn 500 |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 1,144 | 2,740 | 5,658 | 8,368 | 10,524 |
| agent-2 | 1,144 | 3,663 | 5,396 | 6,246 | 6,700 |
| agent-3 | 1,144 | 2,250 | 4,026 | 4,727 | 5,225 |
| agent-4 | 1,144 | 3,118 | 5,541 | 6,840 | 7,624 |

Entries are mean net worth at exact recorded turns. The figure includes all turns, all scenarios, and all rotations.

### API, research time, and resources

| Researcher | Calls | Input | Output | Reasoning | Cache read | Cache write | USD settled | Wall s | CPU s | Max sampled MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 27 | 489,778 | 9,021 | 5,133 | 375,846 | 112,355 | $0.022471035 | 304 | 214.7 | 19.8 |
| agent-2 | 54 | 922,551 | 24,784 | 17,602 | 544,683 | 376,207 | $0.065030805 | 386 | 165.0 | 32.4 |
| agent-3 | 52 | 1,094,300 | 20,380 | 14,870 | 573,967 | 518,678 | $0.080929920 | 428 | 228.3 | 77.4 |
| agent-4 | 46 | 884,022 | 18,838 | 12,699 | 546,199 | 335,285 | $0.057045415 | 362 | 170.1 | 82.9 |

Research totals were **179 calls**, **3,390,651 input tokens** and **73,023 output tokens**, including 50,304 reasoning tokens. Cache reads were **2,040,695 (60.2%)** of input and cache writes were 1,342,525. Research cost **$0.225477175**. No reservations remained unresolved. These amounts price provider-reported usage under the archived rate schedule.

| Researcher | Shell calls | Distinct named strategies | Standalone result JSONs | Validated tar versions | Stop |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 21 | 32 | 210 | 1 | finished |
| agent-2 | 45 | 14 | 64 | 1 | finished |
| agent-3 | 43 | 23 | 5 | 1 | finished |
| agent-4 | 39 | 12 | 263 | 1 | finished |

Counts reflect the final workspace snapshot and journal. Batch tables, shell logs, and overwritten draft files mean the result JSON and strategy-file counts do not measure total experiments or research quality. CPU is the recorded cgroup sample, and sampled memory is a lower bound on peak use.

There were **5,213 contested extraction events** and **7,330 same-hub, same-resource, same-turn shared sales** (7,121 biomass, 177 ore, 32 crystals). The event archive records 0 purchased resource units, 0 trades and 0 completed structures.

<!-- END GENERATED RESULTS -->

## Figures

| Figure | Description |
|---|---|
| [Terminal net worth](figures/terminal-net-worth.png) · [SVG](figures/terminal-net-worth.svg) | Full match distributions with minimum and maximum whiskers, plus mean and 95% cluster interval |
| [Paired comparisons](figures/paired-comparisons.png) · [SVG](figures/paired-comparisons.svg) | All six within-scenario contrasts with unadjusted bootstrap intervals |
| [Environmental families](figures/environmental-families.png) · [SVG](figures/environmental-families.svg) | Family means and observed ranges across the three seed means per family |
| [Match trajectories](figures/match-trajectories.png) · [SVG](figures/match-trajectories.svg) | All 501 recorded turns and all 48 matches, with interquartile scenario bands |
| [Operating efficiency](figures/operational-efficiency.png) · [SVG](figures/operational-efficiency.svg) | Investment, revenue, expenses, and extracted units per worker-turn |
| [Research resources](figures/research-resources.png) · [SVG](figures/research-resources.svg) | Research wall time, sampled cgroup CPU totals, and input billing classes |

## Interpretation

The ranking by mean wealth remained Agent 1, Agent 4, Agent 2, Agent 3. Agent 1 finished first in 28 matches and led Agent 4 by 2,901 credits in the paired analysis, with a 95% interval of 1,095 to 4,867. Agent 4’s paired advantage over Agent 2 was 924 credits, with an interval of −95 to 1,939.

All four earned higher mean wealth than in Generation 1. Agent 3’s median rose from 2,034 to 3,865 and terminal suspensions fell from four to two after it selected cap 12. Agent 1’s unchanged entry point also earned a higher mean, while its lower tail worsened and two matches ended suspended. These differences are descriptive. The scenario bank and parts of the roster changed together. A paired comparison substituting one frozen policy at a time against the same opponents and starting positions would be necessary to isolate a version effect.

The recorded development work shows selective revision in response to feedback. Two researchers retained their previous policies after testing alternatives, one tuned a single coordination parameter, and one removed a conditional expansion rule. None of these changes constitutes evidence of a new algorithmic architecture. Research costs and durations describe this cohort’s behavior. The four sessions do not support a statistical relationship between research effort and tournament performance.

The audit verified 48 complete match trajectories, common researcher instructions and model settings, the four frozen bundle hashes and 179 API requests. All four finished voluntarily with no strategy execution failures. Per-agent resource figures use the last archived cgroup sample because this generation has no separate periodic monitoring log. The exact launcher checkout revision was not captured at resume. The manifest records this limitation alongside the archived image IDs and rules.

The next prospective test remains a matched substitution of frozen versions on new administrator-only scenarios. Generation 3 and the final held-out tournament were not started for this documentation.
