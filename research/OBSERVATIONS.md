# Project Delta · Observations and open hypotheses

## Measured in Generation 1

- Four independent runs selected deterministic shortest-path policies coupled to heuristic extraction, exploration, and sale decisions. Their capital choices differed substantially. This is architectural convergence in the observed cohort.
- The five-worker policy extracted the most units per worker-turn. The 11-worker-cap policy earned the highest mean terminal wealth and revenue. The conditional 12-to-14-worker policy won ten matches and also had the greatest downside. Small fleets and high-throughput fleets both had benefits under these rules.
- CPU time and API expenditure describe different work patterns. Agent 1 used the most CPU time and won. Agent 4 used the most API calls and spending. Agent 2 independently stopped after a shorter study. These four observations do not support fitting a spend-to-performance curve.
- Development tests were often favorable under public references. The tournament revealed lower means against the common competitor roster and a substantial downside tail for Agent 3. Development fixtures varied across researchers, so the difference does not identify a causal effect of competitor type.
- Same-turn biomass sales at shared hubs were frequent. Contested extraction was observed across all policies. The policies did not use purchases, inter-organization trades, or construction in the tournament.
- The lowest tournament wealth came from a policy that sometimes won. Mean, first-place rate, and downside exposure describe different properties of the same strategy. A policy can have strong performance in favorable games and still score poorly on the primary mean.
- Three research responses reached the output limit. Each affected researcher recovered independently and submitted. The tournament finished with zero strategy execution failures. Some policies still attempted invalid game actions.

See the [frozen Generation 1 report](generation-01/REPORT.md) for definitions, counts, intervals, and figures.

## Measured in Generation 2

- The two retained policies also earned higher mean net worth on the new scenario bank. The ranking was unchanged. Cross-generation differences combine roster, scenario and policy changes.
- Agent 2’s moderate occupancy penalty won its paired public development comparisons. Agent 3 dropped the proximity expansion trigger after heterogeneous fixture results and prior feedback. Its median and terminal suspension count improved descriptively.
- Agent 1’s avoidance ablation reduced contested extraction frequency and lowered terminal net worth in all four of its recorded fixtures. Fewer shared contests did not translate to higher wealth in those tests.
- All researchers stopped voluntarily after five to seven minutes. The shorter continuation and lower expenditure describe this run. They cannot establish whether prior feedback increased research efficiency.
- Testing the occupancy and fleet changes against their immediate frozen predecessors, under matched scenarios, starting seats and rosters, remains an administrator-only follow-up.

The experiment record and paired development evidence are in the [frozen Generation 2 report](generation-02/REPORT.md).

## Measured in Generation 3

- Three frozen entry points matched Generation 2. Agent 3 alone changed its implementation, using a revised market selector and a lower fleet cap.
- Agent 1 led by mean wealth. Agent 3 led by median and first-place frequency. The scenario-cluster interval for the paired mean difference crossed zero.
- Agent 3’s matched development results favored its routing changes and cap 10 on the recorded public fixtures. Its competitive improvement is descriptive because the scenario bank and roster changed.
- One strategy process had three recorded execution errors in one completed match. The last diagnostic does not identify the initial cause. The affected outcome remains in the reported data.

See the [frozen Generation 3 report](generation-03/REPORT.md) for the experiment evidence and figures. The held-out final is a separate evaluation.

## Hypotheses for subsequent evaluation

| Hypothesis | Alternative explanation | Administrator-only test |
|---|---|---|
| Routable high-value deposits and market selection contribute to robust terminal wealth. | Better starting access, equipment choices, or fleet growth may explain the revenue gap. | Evaluate frozen versions in paired seats with fixed rosters and decompose sale mix, freight, and missed sale events. Use only archived variants for any ablation. |
| Visible activity is a weak proxy for profitable capacity expansion when rival policies are strong. | The observed downside may arise from movement, routing, upgrade behavior, or illegal actions independently of the expansion gate. | Pair the frozen adaptive expansion policy with its previously archived cap-12 variant on fresh scenarios and matched opponent mixes. Predeclare analysis of suspension and upkeep alongside mean wealth. |
| Information purchases have different returns in sparse and frequently contested markets. | The five-worker policy’s quote schedule may simply correlate with otherwise efficient hauling choices. | If preserved controlled variants differ only in quote refresh, compare them at matched seats on an administrator-only scenario bank. |
| Some public development selection effects reduce head-to-head generalization. | Reference fixtures and the tournament may differ in map difficulty, seat fairness, or outcome variation instead. | Cross fresh scenarios and fixed focal starting positions with reference and frozen AI opponent lineups after the next freeze. Compare intervals and tails alongside means. |
| Additional development compute improves policy calibration. | Researchers who already select longer simulation-intensive methods can consume more CPU without gaining from the marginal run. | Compare independent cohorts under prospectively varied compute allowances. Hold model, prices, prompts, and tournament protocol fixed, and analyze cohorts rather than four individual ranks. |

The experiments above should never be passed to current competitors as steering. The four policies retain equal research conditions and receive their defined feedback only.

## Measurement and protocol improvements

- Add parser diagnostics for responses truncated by the API output cap. Stop at the malformed tool boundary and log the reason clearly. Evaluate changes offline before changing a later run’s research harness.
- Sample cgroup high-water memory and preserve monotonic compute counters across container replacement. Distinguish sampled RSS, cgroup memory, CPU time, tool wall time, and competitive decision wall time.
- Build a common, versioned public development benchmark that reporters can apply after freezing submissions while keeping researcher-directed sweeps unrestricted. Keep this benchmark separate from the private paired comparison banks.
- Consider full empirical outcome distributions and suspension recovery trajectories before adding further metrics. The 12-scenario cohort supports useful descriptions but no causal attribution or broad claims about independent algorithm discovery.
