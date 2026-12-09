# Project Delta · Generation 1

**Frozen report.** Four independent GPT-6 Luna researchers built and selected classical policies for The Frontier. Their frozen submissions competed in 48 matches across 12 independent scenarios. Agent 1 led by mean terminal net worth. The workflow stopped at the Generation 2 authorization gate, with its final evaluation still sealed.

This is a record of one experiment. “Agent 1” through “Agent 4” identify independent research sessions and their corresponding frozen strategies. The [living report](../REPORT.md) will track later work. The [manifest](manifest.json) identifies the exact configuration, artifact versions, and local administrator references.

## Experimental setup

All four sessions used `gpt-6-luna` with high reasoning, a request-level maximum of 8,000 output tokens, a configurable 240,000-byte rolling context, a 90-second API request timeout, and 30-minute prompt caching. Each received the same initial instructions, Frontier documentation, and tool schemas. The role instructed them to maximize terminal net worth and generalize to unseen matches, organize and document their own research, use only classical policies, and submit a folder containing `strategy.py`. It prohibited neural policies, pretrained models, competition-time model inference, external services, access to private evaluation data, bypassing isolation, and coordination outside legal game actions. They could submit multiple times and stop voluntarily. The exact instruction record is identified by a digest in the manifest.

| Tool | Function |
|---|---|
| `shell` | Execute workspace commands, write source, manage versions, and run public development simulations |
| `budget` | Inspect API and execution allowances |
| `experiment` | Register a completed experiment with a workspace-relative result artifact |
| `note` | Save an explicit progress note |
| `feedback` | Request protocol-authorized turns from the researcher’s preceding feedback tournament, when available |
| `submit` | Validate and snapshot a submission |
| `finish` | End research with a valid candidate |

Each researcher had **$2**, one CPU, 1,024 MiB memory, 48 processes, a 160 MiB workspace, 600 seconds per shell command, and four hours of wall time. No API request-count cap was set for research. Four researchers could work concurrently. The **$8** Generation 1 authorization was separate from the **$0.25** live smoke and the **$24** experiment-wide research plan. The smoke used a separate workspace and its candidate and conversation were excluded from the research sessions.

Frontier 1.0 is a seeded, partially observed, simultaneous-turn economy. Each 500-turn match uses a 32 × 32 world, five trading hubs, and four organizations that begin with 1,000 credits and three workers. Workers move, extract, trade, scout, and perform other legal actions. Terrain, market liquidity, extraction competition, fleet upkeep, and changing economic and weather conditions affect returns. Biomass regenerates, while ore and crystal deposits deplete. Terminal net worth includes cash, realizable inventory, workers, and structures, less obligations. Operating and settlement details are defined in the [environment rules](../../docs/FRONTIER.md).

Development was researcher-directed using the local SDK, public world generation, public reference opponents, and researcher-selected lineups and seeds. No standard benchmark suite was mandated for their private sweeps. The generation tournament used the same versioned rules with frozen submission bundles, isolated strategy containers, a 10-second initialization limit, a 0.35-second decision limit, and 512 MiB per strategy. There was no competition-time model inference.

### Scenario seeds, versions, and seals

The 12 evaluation seeds were assigned to mixed, rugged, volatile, and scarce families with three independent scenarios each. Four rotations gave each policy one appearance at every starting position per scenario. The exact executed seeds and seat assignments are preserved together in the administrator-only match plan at the path identified in the [manifest](manifest.json). The manifest includes anonymous scenario labels, the plan’s SHA-256 digest, and both recorded Docker image IDs. Final evaluation seeds were neither used nor inspected for this report. This preserves the ability of an authorized administrator to reproduce the run without distributing the seeds in Git.

| Researcher | Frozen submission SHA-256 |
|---|---|
| Agent 1 | `70f988ac2b70ba977abafb2fa31cb7193de2cfd669c61abcf4243657dc099ecb` |
| Agent 2 | `6ba2f865fd0dd75f4c28f8d7e8bc6f4ecee4c826316f4251644da2ea4e68abb5` |
| Agent 3 | `3341e21087c38317e5d96998354131eac8fc6a661a5fd20089ab256e69ddacfc` |
| Agent 4 | `2932743e2a8ded2df34ad1fb24bc608ee313860f3b2f8e1167fee439265cfee8` |

### Statistics

The primary endpoint was mean terminal net worth. Per-strategy means first average the rotations within each scenario, then give each scenario equal weight. Paired comparisons take differences between strategies within each match and average within scenario before resampling. The 95% intervals are percentile bootstrap intervals using 1,200 deterministic resamples of 12 scenario clusters. They are descriptive, with no multiplicity adjustment. Medians, ranges, lower tails, rank, and first-place rates summarize observed matches. The empirical 10th percentile follows the evaluator’s lower order-statistic index `floor((n − 1) × 0.10)`. Environmental family results summarize three independent scenarios each. The shaded trajectory bands are interquartile scenario spread after averaging rotations at each recorded turn.

## Individual researcher behavior

The accounts below combine the frozen Python source with the researchers’ explicit notes and preserved development outputs. All four stopped voluntarily after a valid submission. No researcher exhausted its API or wall-time allocation. No operator assisted strategy development.

### Agent 1 · Market-aware extraction and hauling

The policy cached weighted shortest-path fields, estimated deposit returns per extraction-and-hauling cycle, coordinated nearby assignments with a crowd penalty, and evaluated each site against reachable quoted hubs. It upgraded extraction early and hired to a cap of 11 with a rising cash guard. Previous sales attempts informed a three-turn avoidance rule for a hub-resource book treated as saturated.

Its workspace contained 29 distinct named strategy implementations. Comparisons included unupgraded and upgraded variants, alternate saturation durations, crowd penalties, prospective yield, and fleet caps. Its selected policy averaged **15,339** credits on five public mixed, rugged, scarce, and volatile fixtures against adaptive, crystals, and expansion references. On a further five mixed fixtures it averaged **11,306**. The cap-12, cap-13, and cap-14 variants averaged **14,452**, **14,528**, and **13,440** on the five cross-family fixtures. Cap 13 beat cap 11 on the additional mixed set by **910 credits in total**, but cap 11 led over all ten by **3,149 credits**. It retained the lower cap after that comparison. Its archived account also reports correcting extraction-rate scoring to include equipment levels. It devoted the most CPU time and finished with the highest tournament mean, **9,870**.

Evidence is preserved in `frontier_research/final_results.md`, the fleet-sweep outputs, and the submission journal inside its workspace archive.

### Agent 2 · Compact fleet with cargo and price intelligence

This policy estimated full-cycle returns, routed on known terrain, limited site assignments to two workers, and selected reachable hubs using bids and inventory. It bought cargo upgrades at headquarters, capped the fleet at five, and purchased global intelligence on a 24-turn cadence when the oldest quote exceeded its staleness threshold.

The researcher compared fleet caps of four, five, six, and seven or eight across families. Five workers averaged **8,963** versus **8,466** for six across ten matched public tests and won seven of ten. It chose the 24-turn refresh after comparing no scheduled refresh and a more frequent 12-turn regime. A selected final public fixture returned **18,946** with zero execution errors. It validated two archived submission versions and ended after the shortest research session. Its tournament mean was **6,258**, with the highest measured extraction efficiency per worker-turn.

Evidence is preserved in `frontier/NOTES.md`, `frontier/research_results.json`, the intelligence and fleet-sweep folders, and the submission journal.

### Agent 3 · Conditional expansion under local competition

This deterministic policy persisted deposit targets, reserved resources against same-turn duplication, estimated sale value and travel time, and routed through known terrain. It upgraded extraction at headquarters and targeted 12 workers. Visible active rivalry and cash thresholds could raise the target to 14. During suspension it could retire empty workers toward a floor of three.

In nine public matches against greedy, expansion, and adaptive references, conditional expansion earned **133,179** total credits compared with **127,359** at cap 12, a **4.57%** gain. Against all-passive opponents, the activity gate held the fleet at 12. On two such fixtures, the gated policy returned **28,743** and **20,900** compared with **27,254** and **18,508** under ungated expansion. The researcher retained the gate and reported that its benefit varied by scenario. In the shared tournament it won ten matches but averaged **4,478**, reflecting substantial downside. Its invalid game actions included issuing worker commands on the same turn as retirement, where organization-level retirement takes precedence.

Evidence is preserved in `frontier/research.md`, `frontier/experiments/fleet_comparison.csv`, other sweep artifacts, and the submission journal.

### Agent 4 · Nine workers and selective investment

The policy used risk-aware routes, weighted deposit scores, a cash guard and a nine-worker cap. Its frozen organization policy allocated investment to hiring and made no equipment upgrades. Its exploration heuristic preferred informative frontier tiles and spread out assignments.

The selected version averaged **10,311** over 20 public seeds. In a prior ten-seed sweep, fleet caps eight, nine, and ten averaged **8,232**, **9,087**, and **8,005**. It rejected early cargo upgrades after a positive first subset reversed in the second, producing a combined paired delta of **−303**. It also rejected resource-rate weighting (**−66**), expected-yield weighting (**−376**), and busy-worker goal preclaims (**−917**). Its tournament mean was **6,814**, second by the primary endpoint. Its lead over Agent 2 was small relative to the paired uncertainty.

Evidence is preserved in `runs/research_summary.md`, the revision and sweep outputs, and the submission journal.

## Measured results

All numeric tables below were generated from the local ledgers, observations, trajectories, and verified match results. Credits are the game currency. USD figures refer to the research API.

<!-- BEGIN GENERATED RESULTS -->

### Standings

| Researcher | Mean | 95% interval | Median | Mean rank | Firsts | 10th pct. | Min | Max | Suspended at end | Negative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 9,870 | 8,311 to 11,662 | 8,807 | 1.69 | 28/48 | 5,504 | 2,895 | 18,543 | 0 | 0 |
| agent-4 | 6,814 | 5,640 to 8,069 | 6,644 | 2.52 | 6/48 | 2,999 | 1,892 | 12,770 | 0 | 0 |
| agent-2 | 6,258 | 5,184 to 7,554 | 6,060 | 2.73 | 4/48 | 3,041 | 1,728 | 14,707 | 0 | 0 |
| agent-3 | 4,478 | 2,791 to 6,527 | 2,034 | 3.06 | 10/48 | 228 | -254 | 21,143 | 4 | 2 |

### Paired scenario comparisons

| A | B | Mean A − B | 95% interval | A finished ahead |
| --- | --- | --- | --- | --- |
| agent-1 | agent-2 | 3,612 | 2,507 to 4,685 | 77.1% |
| agent-1 | agent-3 | 5,392 | 3,498 to 7,187 | 75.0% |
| agent-1 | agent-4 | 3,056 | 1,522 to 4,672 | 79.2% |
| agent-2 | agent-3 | 1,780 | 271 to 3,186 | 62.5% |
| agent-2 | agent-4 | -556 | -1,386 to 232 | 41.7% |
| agent-3 | agent-4 | -2,336 | -3,804 to -831 | 31.2% |

### Terminal components and dispersion

| Researcher | Match SD | Cash | Inventory value | Worker salvage | Infrastructure salvage | Obligations |
| --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 4,214 | 9,104 | 285 | 480 | 0 | 0 |
| agent-2 | 2,958 | 6,019 | 32 | 207 | 0 | 0 |
| agent-3 | 5,002 | 3,991 | 58 | 444 | 0 | 16 |
| agent-4 | 2,904 | 6,400 | 32 | 381 | 0 | 0 |

SD describes match-level spread. The remaining columns are mean terminal net-worth components in credits.

### Environmental families

| Researcher | mixed | rugged | volatile | scarce |
| --- | --- | --- | --- | --- |
| agent-1 | 13,521 | 7,088 | 9,252 | 9,620 |
| agent-4 | 9,298 | 6,247 | 6,779 | 4,932 |
| agent-2 | 8,928 | 5,595 | 5,451 | 5,057 |
| agent-3 | 6,279 | 4,331 | 5,308 | 1,993 |

Each family contains three independent scenarios and 12 matches.

### Capital and operating results

| Researcher | Sale revenue | Investment | Paid upkeep and obligations | Movement cost | Ending cash | Peak fleet | Worker-turns | Suspended turns | Illegal actions | Decision wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 16,853 | 1,888 | 5,957 | 903 | 9,104 | 10.88 | 4,683 | 0.0 | 0.0 | 9.83 |
| agent-4 | 12,154 | 900 | 5,149 | 705 | 6,400 | 9.00 | 4,397 | 0.0 | 0.0 | 6.97 |
| agent-2 | 8,480 | 553 | 2,489 | 298 | 6,019 | 5.00 | 2,489 | 0.0 | 0.0 | 6.23 |
| agent-3 | 13,491 | 2,526 | 7,037 | 1,140 | 3,991 | 12.58 | 5,201 | 42.1 | 8.1 | 7.74 |

These are per-match means. Costs are recorded counters, so the columns do not constitute a cash-flow reconciliation. Execution errors were zero for every strategy.

| Researcher | Biomass sold | Ore sold | Crystals sold | Extracted units / worker-turn | Contested extraction involvements |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 2,064 | 894 | 295 | 0.716 | 50.4 |
| agent-4 | 2,378 | 554 | 163 | 0.710 | 86.0 |
| agent-2 | 1,706 | 529 | 98 | 0.962 | 45.3 |
| agent-3 | 2,248 | 853 | 173 | 0.638 | 47.6 |

### Trajectory checkpoints

| Researcher | Turn 0 | Turn 100 | Turn 250 | Turn 400 | Turn 500 |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 1,144 | 2,476 | 5,059 | 8,353 | 9,870 |
| agent-2 | 1,144 | 3,303 | 4,861 | 5,865 | 6,258 |
| agent-3 | 1,144 | 1,739 | 3,097 | 4,145 | 4,478 |
| agent-4 | 1,144 | 2,731 | 4,782 | 6,285 | 6,814 |

Entries are mean net worth at exact recorded turns. The figure includes all turns, all scenarios, and all rotations.

### API, research time, and resources

| Researcher | Calls | Input | Output | Reasoning | Cache read | Cache write | USD settled | Wall s | CPU s | Max sampled MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| agent-1 | 61 | 1,158,302 | 41,361 | 26,942 | 648,418 | 508,219 | $0.090858555 | 2,434 | 2,109.9 | 15.1 |
| agent-2 | 40 | 662,207 | 25,468 | 14,940 | 348,909 | 311,694 | $0.055345240 | 253 | 60.2 | 24.9 |
| agent-3 | 83 | 1,622,498 | 43,018 | 25,142 | 704,090 | 916,676 | $0.143307600 | 1,051 | 710.8 | 69.0 |
| agent-4 | 98 | 1,926,574 | 56,253 | 38,436 | 910,281 | 1,014,516 | $0.164221510 | 923 | 464.5 | 81.9 |

Research totals were **282 calls**, **5,369,581 input tokens** and **166,100 output tokens**, including 105,460 reasoning tokens. Cache reads were **2,611,698 (48.6%)** of input and cache writes were 2,751,105. Research cost **$0.453732905**. The separate smoke cost **$0.000428800** for 4 calls, 2,773 input and 303 output tokens. Combined cost was **$0.454161705**. No reservations remained unresolved. These amounts price provider-reported usage under the archived rate schedule.

| Researcher | Shell calls | Distinct named strategies | Standalone result JSONs | Validated tar versions | Stop |
| --- | --- | --- | --- | --- | --- |
| agent-1 | 53 | 29 | 189 | 1 | finished |
| agent-2 | 33 | 8 | 64 | 2 | finished |
| agent-3 | 77 | 11 | 5 | 1 | finished |
| agent-4 | 91 | 6 | 192 | 1 | finished |

Counts reflect the final workspace snapshot and journal. Batch tables, shell logs, and overwritten draft files mean the result JSON and strategy-file counts do not measure total experiments or research quality. CPU is the recorded cgroup sample, and sampled memory is a lower bound on peak use.

There were **5,424 contested extraction events** and **8,820 same-hub, same-resource, same-turn shared sales** (8,599 biomass, 193 ore, 28 crystals). The event archive records 0 purchased resource units, 0 trades and 0 completed structures.

<!-- END GENERATED RESULTS -->

## Figures

![Terminal wealth distributions and cluster intervals](figures/terminal-net-worth.png)

**Figure 1.** Left, boxplots use all 48 matches per policy with whiskers extending to the observed minimum and maximum. Right, means and 95% scenario-cluster bootstrap intervals. [SVG](figures/terminal-net-worth.svg)

![Paired scenario comparisons](figures/paired-comparisons.png)

**Figure 2.** All six paired contrasts. Points are mean differences and bars are scenario-cluster bootstrap intervals. Positive values favor the first named agent. [SVG](figures/paired-comparisons.svg)

![Performance in four environmental families](figures/environmental-families.png)

**Figure 3.** Family means with the range of the three scenario means, each averaged across four rotations. Ranges show observed variation. [SVG](figures/environmental-families.svg)

![Per-turn economic and fleet trajectories](figures/match-trajectories.png)

**Figure 4.** Means across 12 scenarios at all 501 recorded turns, including turn zero. Bands show the scenario interquartile spread. Every rotation enters the scenario averages, including suspended and negative-wealth outcomes. No missing turns were filled or smoothed. [SVG](figures/match-trajectories.svg)

![Costs revenue and extraction efficiency](figures/operational-efficiency.png)

**Figure 5.** Recorded mean sale revenue, investment, paid upkeep and obligations, movement cost, and extracted units per worker-turn. Flows are shown as nonnegative magnitudes to distinguish expense categories without implying an accounting reconciliation. [SVG](figures/operational-efficiency.svg)

![Wall time CPU time and cache costs by researcher](figures/research-resources.png)

**Figure 6.** Wall time and sampled cgroup CPU totals, plus provider-reported input tokens by billing class. Output and reasoning tokens appear in the table. [SVG](figures/research-resources.svg)

## Scientific interpretation

**Convergence.** All four policies independently used deterministic routing and heuristic deposit-to-market valuation. The shared rules, common documentation, same model, and readily available public reference implementations are plausible contributors. This design cannot separate those influences. The code does establish that the four submissions use related architectures, with distinct valuation and control rules.

**Capital allocation.** Agent 2 reached five workers and recorded the highest extraction per worker-turn. Agent 1’s mean peak fleet was 10.88 and it generated the most sale revenue. Agent 4 reached nine with investment confined to hiring. Agent 3 averaged a peak of 12.58, sold the most units per match, and paid the most investment and operating costs. It posted the highest single result at 21,143 credits and won more often than Agents 2 and 4, but had the lowest mean and pronounced downside. This is evidence of divergent risk profiles in these policies. It does not identify fleet size as the cause because deposit selection, upgrades, selling, and exposure to other strategies differed at the same time.

**Thoroughness and spending.** Agent 1 used the most wall time and CPU, Agent 4 made the most API calls and spent the most, and Agent 2 ended quickly after paired experiments. Named candidates, saved outcomes, and tool invocations capture different aspects of the work. Agent 3 recorded much of its evidence in aggregated tables and logs, so a count of standalone JSONs understates its documented experimentation. The four-point ordering provides no statistical relationship between spending or compute and fitness. Even the winner’s greater CPU use cannot be interpreted causally.

**Generalization and possible selection effects.** Public development had materially different opponents and seat mixtures. The highest documented development means exceeded competitive means for all four, and Agent 3’s selective expansion advantage on references did not translate into a robust multiplayer result. Contested resource and market behavior, stronger coordination by opponents, different seeds, and selection on development performance offer competing explanations. The data raise a risk of development-environment overfitting but do not isolate it. A common prospective benchmark crossed with opponent type, with frozen versions in paired scenarios, would make this easier to investigate.

**Emergent play.** The policies largely converged on extracting and selling, with no observed purchases, inter-organization trades, or structures built. Shared biomass sales were much more frequent than shared ore or crystal sales. Agent 1 extracted more crystals per match than any peer and recorded the highest average revenue. Agent 3’s retirement rule was exercised during liquidity stress. At turn 100 Agent 2 led on mean wealth, while Agent 1 led by turn 250 and widened the gap by the finish. These observations describe the interaction of the four submitted policies. Alternative strategies remain untested. Market-level counts identify coincident activity, without attributing individual price movements to one agent.

**Failures.** All 48 matches completed and the evaluator recorded no strategy execution failures. Three researchers each hit the model output cap once, producing incomplete tool arguments, and recovered independently. Some submitted actions were illegal under game rules and were handled by the simulator’s wait behavior. Agent 3’s retirement and worker-action conflict is one example. The execution, protocol and simulator outcomes are separate from competitive underperformance.

## Limitations

- Four researchers on one shared model configuration form one cohort. Even 48 matches do not increase the number of independently developed strategies.
- Twelve independent scenarios offer limited coverage. Each environmental family has only three independent scenarios. The paired intervals describe this roster and scenario protocol, without correcting for multiple comparisons.
- Scenario balance is imperfect. Earlier reference tests found a seat effect, which this tournament reduces through rotation. Rotations do not cover all possible opponent permutations or prove equal positions on every map.
- Development evidence was researcher-selected. Experiments varied by lineups, thresholds, seeds, and what the researcher recorded. Comparing a selected development result against the tournament introduces selection bias.
- The synthetic regime dynamics, reserve distributions, price rules and absence of explicit modeling of real-world institutions limit external validity. These results concern The Frontier under version 1.0.
- Sampled memory can miss transient peaks and the cgroup CPU totals are administrative measurements. Archive counts establish what survived in the final checkpoint and journal, while overwritten or discarded intermediate files may be represented only by recorded operations.
- Model output is nondeterministic. Frozen strategies and execution settings support recreation of matches, while rerunning the research itself may produce different algorithms or decisions.

## Prospective evaluation

The [evaluation protocol](../METHODOLOGY.md) specifies that later comparisons use fresh matched scenarios and frozen historical strategies. Fix primary endpoints, lineups, rotation design, and handling of failed matches before opening results. Keep the final held-out tournament separate from feedback and administrator-only comparisons. Retain the protocol boundary around researcher feedback. No subsequent generation was started to create this report.
