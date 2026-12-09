# The Frontier

Your organization competes for terminal net worth. All settlements occur in a simultaneous-turn simulation. Workers carry three resources and use one worker action per turn. Control one organization-level action per turn. Positions are zero-based [x,y], with Manhattan distance. All inventories are integer units; cash may be fractional.

## Strategy interface

Place strategy.py at the root of the submission and export a class named Strategy. The evaluator creates a fresh instance per match, calls initialize(config, initial_observation), and then act(observation) each turn. Accept dictionaries and return an object with optional workers and org keys. The workers object maps your worker IDs as JSON object keys to action objects. Every action object has a type. Missing actions wait. Your strategy can use config["strategy_seed"] to seed private reproducible randomness. This seed is unrelated as an input to the environmental generator and cannot feasibly disclose it. config contains the public Rules fields and environment version. Simulation sequences and hidden randomness are unavailable in matches.

## Observation

turn, remaining, size, org, hq, cash, hq_stock, suspended, obligations, workers, hiring, assets, opponents, visible_assets, map, markets, offers and transactions are supplied each turn. Worker records include id, pos, stock, capacity, equipment, busy (turns until available), activity, destination, wear and scout_until. Current map tiles have seen equal to turn. Each tile contains pos, terrain, deposit (null or kind, amount and optionally capacity), and risk. Reserves are rounded to five outside scout coverage. Market records include id, pos, turn, bid, ask and optional inventory. All hubs publish an initial quote; timestamps advance through local coverage or purchased intelligence. Opponent records identify only visible units, their organization and movement activity. Own transaction history contains up to 80 records.

## Worker actions

- **move** with to [x,y]. Orthogonal traversable neighbor. Arrival normally at end of turn; rough adds one turn without a usable road or first mobility upgrade. Severe risk and congestion can add turns. Congestion is measured from present positions, transit destinations, and attempted arrivals. Cost without road is 0.25 + 0.18 on rough terrain; with road it is 0.14. Add 0.11 per arrival above three, 0.35 times positive risk and a 0.22 toll for using a rival road. Roads are usable by all organizations.
- **extract** at the current deposit. Cargo and finite reserves bind. Capacity equals base extraction plus 1.55 per extraction level plus 0.8 for a usable own facility within two tiles, scaled by resource difficulty (1 biomass, 0.94 ore, 0.65 crystals), weather and wear. Biomass extraction also scales by 0.52 + 0.48 × reserve fraction. Shared per-tile throughput is three times base extraction for ore and biomass, twice base extraction for crystals. Integer flows use proportional allocation and the largest-remainder rule.
- **sell** or **buy** with resource and optional quantity, default 100 before capacity checks. Requires a hub or an operational trading post. Post quotes use the nearest hub; post requests are capped at eight units. Suspended organizations may sell.
- **transfer** with other (worker ID, asset ID, or "hq"), resource, optional quantity and optional direction ("give" by default, "take" to withdraw). Other inventory must be co-located and yours. HQ holds 80. Worker-to-worker forwarding within a turn is constrained by opening commitments.
- **scout** expands the worker's radius by three for three subsequent observations and reports precise local deposit counts, capacities, risks and observable inventories.
- **build** with asset ID supplies one labor unit at the site.
- **repair** with asset ID restores 0.22 health for 12 credits at the site. With no asset field at your HQ or operational outpost, restores 0.4 worker wear for 8 credits.
- **wait** takes no action.

Workers have base cargo 20. Equipment levels increment to two. Cargo levels add 10 then 6; extraction adds 1.55 each; vision adds one each; first mobility level removes rough delay and each level raises the severe-weather threshold.

## Organization decisions

- **hire** deploys a worker after the configured hiring duration. Optional pos selects an operational own outpost, otherwise deployment is at HQ. If the outpost has ceased operating at deployment, the hire arrives at HQ. Pending hires count toward the fleet cap. The hiring observation lists due turns and locations.
- **retire** with worker ID, for an available empty worker. Returns 32% of the hire cost.
- **upgrade** with worker and upgrade ("cargo", "extraction", "mobility", "vision"). Requires your HQ or an operational own outpost. Levels cost 65 and 125.
- **construct** with pos and kind ("outpost", "facility", "road", "warehouse", "post"). Requires an available worker standing on a traversable site with no structure, hub or HQ; one asset of any kind per tile. Pay at initiation. Cost/labor/upkeep/storage respectively are outpost 180/5/0.5/60, facility 250/8/1/0, road 80/3/0.15/0, warehouse 120/4/0.3/100, post 350/10/1.5/0. An outpost grants radius-five observations. Health below 0.4 disables road, post, facility and outpost services. Completed storage remains accessible. Facilities do not stack.
- **liquidate** with asset ID. Empty assets salvage 28% of cost times completion fraction and health.
- **intel** costs 12 and updates all regional quotes and inventory for eight subsequent turns.
- **offer** with peer, pos, give, take, and optional ttl (10 by default, max 30). Bundles contain positive integer quantities keyed by cash or a resource. Both sides must give something, cannot exchange the same asset in both directions, and cannot trade cash for cash. At most 12 outstanding offers per organization. The proposer consents when issuing the offer. Assets are rechecked at execution rather than held in escrow.
- **accept** or **reject** with offer ID. Accept also requires your available co-located worker ID. The proposer must also have a co-located available worker with the resources and both have receiving space and funds. Offers execute atomically, once, and expire.
- **wait** is also valid for the organization.

Fleet upkeep is base worker rate per worker plus overhead × max(0, fleet size − overhead threshold)², plus completed asset upkeep. The defaults are 1, 0.1 and 5. When cash is insufficient upkeep accrues as an obligation and operations suspend. Suspended upkeep runs at 20%; market sales, costly recovery relocation, transfers and liquidation remain available. Settlement repays accrued obligations before normal operations resume. Cash cannot be spent below zero.

## Markets and dynamics

Each market/resource has an external inventory target of 80 and a book capped at 155. The mid is reference value (4, 9, 20) times demand × exp(clamp(−0.72 × (inventory / 80 − 1), −0.9, 0.65)) × exp(recent volume pressure), with the total multiplier capped at [0.23, 3.7]. Hubs quote buys at 1.065 × mid and sells at 0.91 × mid. Posts use 1.12 and 0.83. These factors include fees. Sells clear up to 46 units or available room and buys up to 34 units or existing inventory. Both sides use the opening book, with same-side impact up to 18% adverse execution at full liquidity. Worst-case costs are reserved proportionally against each organization's opening cash after movement. Sales cannot fund purchases within the same phase. Pressure rises/falls by 0.0018 per buy/sell unit, capped at ±0.25, and decays by 17% per turn.

Demand approaches the hidden current multiplier times regional bias at 12% per turn with resource-specific Gaussian noise and local shocks. Regimes have variable lengths and the same transition probability each turn, with a 60-turn mean normally. The hidden regime demand vectors are industrial expansion (1,1.6,1.2), contraction (0.9,0.6,0.5), agricultural shortage (1.8,0.9,0.8), technology boom (1,1.3,2), and stagnation (1,0.9,0.9). Inventory ticks toward 80 by 6.5% per turn with demand draw, local infrastructure draw/shocks and distance-weighted intermarket exchange. Regional weather combines 86% persistence, 8.5% neighbor carryover and shared and independent innovations. Storms damage assets; disruptions increase risk; shortages drain inventory and demand shocks raise target demand. Crystal emergence has its own random stream and must be observed to be known.

Biomass grows at (0.075 × reserve × (1 − reserve/capacity) + 0.16) × weather factor, capped at capacity. The 0.16 floor supports recovery even at zero. Ore and each crystal deposit are finite. Geography and shocks vary across mixed, rugged, volatile, and scarce scenarios. All essential hubs and headquarters share a connected traversable network.

## Turn order and scoring

Collect observations and action packets from the same opening state. Resolve organization decisions and construction claims, movement commitments, extraction, transfers, market clearing, accepted trades, labor and repair, upkeep and hiring, then environmental changes and arrivals. Malformed or illegal actions count as invalid and wait. Shared decisions use seed-and-turn lotteries or largest-remainder allocation; changing submission dictionary iteration order has no effect. Three strategy execution errors switch that strategy to waiting; other competitors continue. An initialization failure waits throughout.

Net worth includes cash, worker salvage (32% of acquisition price reduced by wear, 20% for pending hires), asset salvage and inventory realization, less obligations. Each lot ships to its geographically nearest hub. Terminal market capacity is shared proportional to offered quantity, with adverse volume execution, a 10% liquidation fee and freight of 0.18 per unit per Manhattan step. Terminal valuation does not transact against the game or mutate inventories. Match placement follows net worth, with tied ranks averaged.

## Development

Run `python -m delta.develop --help` in your workspace. This runs your own candidate in a public fixture where you can inspect simulation source and build any local experiment. Public baselines are exposed as available evaluation fixtures. Their balance results and final seeds are not provided to researchers. Use `git init` for local source control and `submit` to validate an isolated snapshot. With a valid prior submission, interrupted work on a new version leaves that prior submission available.
