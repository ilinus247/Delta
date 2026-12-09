# Implementation status

## Checklist

- [x] Inspect the working tree, Python, Docker, and the GitHub remote.
- [x] Implement The Frontier world, economy, shared turn resolution, observations, and scoring.
- [x] Implement reference strategy families, run a balance matrix, profile headless execution, and version the rules.
- [x] Implement the public development SDK and separate isolated research and match runtimes.
- [x] Implement the OpenAI tool loop, journaling, context retention, persistent budgets, and submission recovery.
- [x] Implement multi-generation scheduling, feedback, freeze/hashing, private final scenarios, and archives.
- [x] Implement replay, arena visualization, research artifacts, tournament reports, and experiment controls.
- [x] Verify simulator behavior, accounting, sandbox probes, OpenAI wire shape, and isolated mock orchestration.
- [x] Test the dashboard through its real HTTP server with Playwright and headless Chrome.
- [x] Provide launch commands and separate researcher and operator documentation.

## Observed verification

- Docker Desktop reported Linux Docker 29.10.1 after restarting the app to restore its missing socket. The research and competition images built on Apple Silicon.
- The deterministic reference matrix ran 128 × 500-turn matches. Results, position effects, and limits are in [the balance report](docs/BALANCE.md). A profiled 500-turn reference match took about 2.04 seconds under cProfile. Reference decisions and observation construction were the largest measured costs.
- `DELTA_DOCKER_TESTS=1 python -m unittest discover -s tests -v` passed 25 tests. The Docker probes attempted denied reads, SDK writes, secret/environment access, networking, process and disk exhaustion, memory exhaustion, timeouts, malformed strategy responses, and across-match persistence. Loopback HTTP and OpenAI SDK tests used real transports with an offline API fixture.
- `./launch dry` completed an isolated four-agent, two-generation run with feedback and an independent final match. The browser integration additionally exercised paid authorization gating, duplicate launch handling, pause/resume, stop/restart, replay, workspace artifacts, offline recovery, and frozen historical comparison. The browser test checks completed output and zero mock API costs.
- No OpenAI endpoint was contacted and no API credits were spent. The API adapter was exercised through the official SDK with an in-process transport.
- GitHub authenticated with elevated network access, and the existing origin was verified private. Local permission restrictions on Git metadata changes and the Docker socket required escalated tool execution. The existing staged JetBrains files were excluded from project commits.

## Architecture decisions

- Use two Docker images with bounded tmpfs and a narrow JSON Lines match protocol. Strategy code never loads in the trusted evaluator. Snapshots, rather than host mounts, provide persistent workspaces.
- Reserve the documented full context ceiling plus maximum output at worst-case configured rates. This deliberately reduces budget utilization near the cap in exchange for an upper bound independent of tokenizer estimates.
- Use explicit private seed banks, seed rotations, seed-level bootstrap intervals, and terminal net worth as the primary tournament measure.
- Keep the spectator bound to loopback and default archives outside the repository and OneDrive.
- Preserve replay frames separately from compact chart trajectories. Keep researcher feedback scoped to the receiving seat.
- Reuse the existing private repository. Maintain milestone commits on main.

## Limits and next validation

Paid model availability, output quality, and actual billing remain unverified until a user-authorized smoke test. Deployment does not establish that arbitrary Python obeys the classical-algorithm rule. Inspect frozen source and artifacts to audit that rule. Docker isolation has residual runtime and shared-host risks. Reference experiments show variation across lineups and scenarios, but do not establish equilibrium, absence of dominant strategies, or strong balance for every infrastructure investment.

To resume verification, run `uv sync`, `./launch build`, and `./launch`. Use **Load short dry-run settings** in the dashboard or run `./launch dry` while the dashboard is stopped. See [Operations](docs/OPERATIONS.md) for the test commands and recovery behavior.

## First real experiment preflight

- [x] Verify GPT-6 Luna pricing, cache tiers, reasoning, quotas, and tool capabilities against official documentation.
- [x] Add cache-aware token reconciliation, budget reservations and a persistent per-generation spending gate.
- [x] Prepare four Luna researchers with high reasoning, $2 each, three generations, a $24 lifetime cap, and separate $0.25 smoke.
- [x] Improve long-session context and local experiment capacity, research artifacts and usage telemetry.
- [x] Validate hidden credential entry with a throwaway value, then verify a user credential was configured without exposing it.
- [x] Obtain explicit authorization for the $0.25 smoke plus generation 1's $8.
- [x] Run the live smoke, then automatically run generation 1 and its tournament if smoke succeeds.
- [x] Complete generation 1 and stop at the generation 2 approval gate.

Audit findings fixed include missing cache-write charges, approval that previously inherited
across all generations, tool results regularly reappearing in full context, oversized filesystem
pressure from coincident tournament containers, and an early finish without any valid candidate.
The revised dashboard distinguishes reservations from provider-reported usage costs and shows
recorded token/cache metrics, experiments, and active tools. The installed SDK was first verified with
an offline API implementation before the separately authorized live smoke.

The preflight suite passed 32 tests with Docker enabled, including an offline-model smoke
with four tool calls, candidate creation, a development artifact, a frozen submission,
and usage reconciliation. Playwright passed the two-generation four-agent dry run through
the dashboard and exercised pause, interruption, recovery, artifacts, replay, and comparison.
Docker Desktop reported 11 Linux VM CPUs and approximately 7.75 GiB memory.

The authorized live GPT-6 Luna smoke completed in four API requests with validated
sandbox file creation, a development run, a submission and settled usage. Its workspace
was kept separate from the competing researchers. All four generation 1 researchers
independently finished and submitted candidates. The complete 48-match feedback tournament
ran 12 independent scenarios with four starting positions per scenario and no strategy
execution failures. The private archive retains the smoke and generation ledgers, candidate
versions, frozen submissions, replay, feedback, and monitoring data. The generation audit
verified provider-reported model IDs, token billing, hashes, balancing, trajectory completeness,
and no requests for generation 2. No private artifacts or scenario seeds are in this repository.
The platform is paused at the generation 2 gate.

## Generation 1 scientific documentation

- [x] Preserve a frozen Generation 1 chapter, with a separate living experiment report,
  methodology and hypotheses in `research/`.
- [x] Generate all aggregate measurements and six publication figures in PNG and SVG
  from the sealed ledger, 48 matches and all recorded trajectory turns.
- [x] Record reproducibility metadata, container IDs, submission hashes and local
  administrator references. The exact match seeds and restricted artifacts stay local.
- [x] Document prospective historical comparisons and a separate final held-out design.
  The administrator reports are outside the research SDK and sandbox mounts.

This documentation pass did not change Generation 1 artifacts or results, issue
OpenAI requests, or start Generation 2.

## Generation 2 scientific documentation

Generation 2 completed 48 matches and stopped at the Generation 3 authorization
gate. The frozen report in `research/generation-02/` documents the four research
programs, paired public-fixture experiments, full tournament and API aggregates,
and six figures in PNG and SVG. The manifest references the private match plan,
workspaces, and frozen submissions. Documentation regenerated from the archive
without modifying either generation, reading the final scenario bank, or making
additional API calls.

## Generation 3 scientific documentation

The frozen chapter in `research/generation-03/` documents the archived development
experiments, 48 feedback matches, usage and execution results, and six figures
in PNG and SVG. The manifest links the private archive through logical references.
Neither the generation artifacts nor the separate held-out tournament were modified.
No additional model requests were initiated for this documentation.


## V1 closeout

- [x] Verify all 128 held-out results, fresh scenario coverage, recorded costs and frozen hashes.
- [x] Document runtime failures and archive limitations without modifying historical results.
- [x] Prepare and test the independent, Docker-isolated cross-generation evaluator.
- [x] Seal the comparison design before drawing inference about revisions.

<!-- BEGIN GENERATED RESULTS -->

The sealed comparison completed all 320 matches across 16 independent scenarios. See the [paired study](research/cross-generation/REPORT.md). The private archive retains match results, trajectories, frozen-source copies and the exact Docker image export.

<!-- END GENERATED RESULTS -->

## V1 public-release preparation

The portfolio README now introduces the research question, separates the trusted
orchestrator from evaluator sandboxes, and reports the held-out and matched
results, paid expenditure, and statistical limits. Mock screenshots and
publication figures are included with the checkout.

A fresh clone passed locked installation, Docker image builds, two mock
generations, 34 tests with Docker probes, and browser acceptance. The audit
found no stored credentials or exact evaluation seeds. Historical Git metadata
includes a personal email. The release checklist recommends an owner-approved
MIT license and a sanitized public snapshot if the historical address should
stay private. Repository visibility and historical experiment records were
unchanged.
