# Frontier 1.0 balance evidence

The initial requested game and upkeep defaults were retained for version `frontier-1.0`. A fixed public test matrix ran 128 headless 500-turn matches, 64,000 turns total. Each of four rosters used eight independent seeds in the 8700–8707 range. Each seed covered all four starting positions per policy and was assigned one of the mixed, rugged, volatile, or scarce families. The roster comparisons reuse seeds and are paired rather than independent. The matrix uses hand-written policy families and is separate from paid runs and private scenarios.

| Roster | Mean net worth by strategy, credits |
| --- | --- |
| Low-activity controls | Adaptive 9,725, expansion 6,093, random 185, passive 42 |
| Production and growth | Adaptive 8,211, conservative 7,560, greedy 7,414, expansion 5,052 |
| Resource focus | Diversified 8,556, ore 7,823, crystals 7,771, biomass 7,008 |
| Mixed production | Diversified 8,301, adaptive 7,788, ore 6,827, expansion 4,766 |

Expansion placed first in roughly 22–28% of its matches but had weaker averages. Its mixed-production mean varied from 2,549 in rugged scenarios to 6,491 in volatile ones. Every specialized policy won at least one match in the specialist roster. Biomass focus earned the lowest mean in that roster and varied less across the four family means. Passive waiting depleted operating cash and finished suspended in all 32 control-roster matches. Tested production policies finished solvent in this matrix. Mixed production reduced the expansion mean by 22% versus the low-activity roster. These observations depend on the tested policies, which do not exhaust possible infrastructure, arbitrage, trade or adversarial choices.

The fourth seat had a higher unconditional mean than the first for each tested roster. For mixed production the means were about 8,020 and 6,333. Each policy was rotated through every seat, so the seat effect did not privilege a policy in aggregate. This small balanced matrix is insufficient to establish map fairness on every seed. Counterbalancing remains enabled for actual tournaments. The implementation tests contested resource accounting, shared transaction capacity, spread and price impact, construction costs and upkeep, atomic settlement, and liquidation capacity. The reference matrix did not quantify the marginal competitive return for each infrastructure type or establish strategy dominance.
