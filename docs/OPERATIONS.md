# Operating Project Delta

## Components

| Component | Entry point |
| --- | --- |
| Environment specification, mechanics, observations, scoring | `delta.frontier.Rules` and `Frontier` |
| References and development CLI | `delta.baselines` and `python -m delta.develop` |
| Strategy RPC inside containers | `delta.worker` and `delta.sandbox.ContainerStrategy` |
| Research workspace tools and journal | `delta.research.Session` and `delta.sandbox.ResearchBox` |
| OpenAI adapter and spending | `delta.research.OpenAIResearch` and `delta.budget.Ledger` |
| Generation scheduling, private seeds and freeze | `delta.experiment.Experiment` |
| Evaluation, replay and statistical summaries | `delta.tournament` |
| Dashboard and local API | `delta.server` and `delta/web` |

The Linux research image contains the public environment, references, game documentation, Git, NumPy, SciPy, pandas, scikit-learn and matplotlib. The competition image contains the scientific libraries and RPC entry point. The trusted host imports only trusted simulation code. Competition messages contain the observation, initial public configuration with a separate private policy RNG seed, and returned JSON actions. The development command imports your candidate inside the research container where you own the experiment.

Researchers can issue arbitrary shell commands within their private container, including edits, builds, self-authored trials and local Git operations. Use file-based notes for long sessions. The harness retains raw API request/response records and tool markers, and removes older complete exchanges from active context as the serialized context grows. A small reminder points the researcher to durable notes. Tool invocations interrupted after their marker are surfaced to the researcher for inspection before retry. Workers are always given the same instruction and resource limits. Wall time is per agent and includes elapsed time while paused or offline. API and container operations already in flight drain up to their configured deadlines. A stopped run can be resumed from the selected archive.

The dashboard and archive use an OS advisory lease to avoid concurrent controllers. It listens on IPv4 loopback, checks the loopback Host header and same-origin request controls, and serves a locally generated mutation token. Do not publish or bind this dashboard to a remote interface. Any user or process with access to the trusted local desktop and filesystem is within the spectator trust boundary.

## First live experiment

The provider lists `gpt-6-luna` on paid Build, Launch and Grow tiers. Availability
for a particular key remains an authentication and entitlement check for the live
smoke. Luna supports Responses function calling with `none`, `low`, `medium`,
`high`, `xhigh` and `max` reasoning. The model limits are 1,050,000 context tokens
and 128,000 output tokens, including reasoning. The experiment defaults to `high`
with an 8,000-output-token request cap. The active history defaults to 240,000 serialized
bytes, configurable up to 600,000 bytes. Older complete tool exchanges roll out as a
unit. Explicit notes are retained in the archive and surfaced after compaction. Large
tool results stay in the journal or workspace and feed bounded previews to the model;
redirect full simulation logs into files for selective inspection. Research can
finish early with a validated current or retained candidate.

| Standard direct Luna rate per million tokens | At most 272,000 input tokens | Above 272,000 input tokens |
| --- | ---: | ---: |
| Ordinary input | $0.10 | $0.20 |
| Cached input | $0.01 | $0.02 |
| 30-minute cache write | $0.125 | $0.25 |
| 12-hour cache write | $0.25 | $0.50 |
| Output including reasoning | $0.50 | $0.75 |

Requests use the direct standard Responses API and 30-minute automatic cache writes
for research. Stable developer messages and per-session cache keys allow prefix
reuse. The smoke uses explicit cache mode without breakpoints to avoid cache writes,
so its worst-case reservation fits under $0.25. The longer cache lifetime is documented
for comparison and is unavailable in the launcher. The ledger reserves the full model
context at its highest applicable rate plus output at the configured cap. Provider
usage reconciles uncached input, reads, writes and output at their respective prices.
Unknown usage or a lost response retains its full reservation. The dashboard
distinguishes held amounts from the settled estimate derived from usage. It is
not an account invoice. A request near exhaustion may be blocked with an unspent
balance below the conservative reservation.

Configure credentials with the local `./launch configure-key` prompt. The macOS
credential lives in a separate user-only Application Support directory, and the
trusted API client reads it directly. Docker receives neither the key nor access
to the file. Keep key entry separate from the paid authorization phrase in the
dashboard. Each generation requires its own live authorization. Generation 1 has
an $8 aggregate and $2 per-seat enforced limit. Generations 2 and 3 remain blocked
until explicitly approved. The final held-out competition involves no model requests.

The smoke has its own persistent $0.25 ledger and workspace under
`smoke-tests/first-api-smoke`. It requires consecutive paid Responses, sandbox
file creation and execution, a development result, a validated submission, a
successful finish, and settled token accounting. Smoke artifacts are never
copied into a researcher workspace. A successful smoke report is reused during
startup recovery. A smoke failure leaves first-generation research stopped.
Credentials and approval are necessary for the live smoke. Offline Docker tests
exercise the same harness using fabricated provider responses with independently
checked accounting.

The initial local configuration uses four 1-CPU, 1-GiB research containers,
160-MiB workspaces, 10-minute command deadlines and four-hour researcher sessions.
Each competition strategy container is capped separately at 512 MiB. On the
tested Docker Desktop Linux VM with 11 CPUs and about 7.75 GiB of memory, default
research and tournament concurrency have separate phases and fit these allocation
limits. Sweeps can be implemented as arbitrary scripts or split across checkpointed
commands. The dashboard shows reported usage, cache counts, actual tool durations,
resource samples, and artifacts linked by the researcher through the experiment tool.

[Official model details](https://developers.openai.com/api/docs/models/gpt-6-luna) ·
[Pricing](https://developers.openai.com/api/docs/pricing) ·
[Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)

## Evaluation and artifacts

Defaults schedule 12 independent seeds × four rotations per feedback tournament and 32 independent seeds × four rotations in the final. Seeds are generated with the host OS RNG into separate banks. Schedule order uses a reproducible seed-derived permutation and cyclic rotations. With full rotation, each strategy starts at each seat once on each scenario. Scenarios cycle through mixed, rugged, volatile, and scarce. Both match count and number of independent scenarios are reported. A shorter rotation count intentionally reduces counterbalancing.

Terminal net worth means are calculated within seed over rotations, then across seeds. This mean is the primary ranking rule. Reports include medians, lower tails, ranks, co-first rates, pairwise win/tie frequencies, resource and operating metrics, modeled suspension, and measured decision time and failures. Seed-cluster percentile bootstrap intervals resample seed averages with 1,200 deterministic draws. Paired comparisons average within-seed differences. Intervals are descriptive, especially with few seeds. Cash movement over ten turns after a hidden regime transition is a trusted diagnostic rather than a causal adaptation estimate. Use historical comparisons with a different roster to investigate composition effects. The interface accepts frozen generation labels or reference competitors for these comparisons. Comparison seeds occupy a separate namespace from feedback and final seeds.

The archive records environment version, rules, image IDs, package metadata, policy seeds derivable from trusted match records, model responses, usage, journals, workspace checkpoints, frozen content hashes, and results. Keep the original checkout and Docker image IDs for replaying strategies under the same implementation. Docker images can be archived using `docker save`. Frame replay uses the actual recorded trajectory and is independent of rerunning strategies. Strategies using system time, operating system entropy, or depending on resource contention may not be exactly reproducible. Model generation itself is not assumed reproducible. The simulator streams frames and per-seat gzip histories. A 500-turn tournament with full histories can use multiple gigabytes. Its location and match parallelism are configurable.

Failed strategy calls result in waits. Three failed decisions disable further calls for that match, and a failed initialization waits throughout. Results retain these cases. Incomplete tournaments have no authoritative completed report. Resume reuses finished matches and restarts incomplete matches from turn zero. All feedback histories are individually scoped. Researchers can request their own observation/action history by match and turn and receive aggregate peer fitness and ranks. Final results and private state are never provided to a research session. Source sharing is disabled by default. Enabling it delivers other frozen submissions only after feedback.

## Isolation

Both runtimes use Docker with a non-root UID, default seccomp, no added capabilities, no-new-privileges, no network or shared IPC, read-only root filesystems, constrained RAM and swap, CPU quota, process cap, and bounded temporary filesystems. The sandbox controller does not mount the Docker socket, credentials, host folders, the project checkout, or peer workspaces. Competition containers are fresh per match and per organization. A request timeout tears down a failed strategy container. A timed-out research tool tears down the container and restores its last accepted workspace snapshot at the next invocation.

Workspace and submission snapshots are bounded regular-file tar archives. The controller rejects links, device entries, unexpected formats, traversal, duplicates, and oversized snapshots. Snapshots preserve local Git history and executable flags. Model processes can fill their own quota, leave background tasks inside their container, or fail a checkpoint. These conditions do not justify running model-generated code on the host. Resource telemetry is sampled after commands on cgroup v2 and is for the current live container. The configured CPU rate and wall time together bound total CPU allocation; they are independent of telemetry.

Docker is an isolation layer rather than a proof against kernel or runtime defects. Use an updated engine, preferably a dedicated local VM for higher assurance. Wall-clock timing, processor caches, and contention are shared-host effects. Isolation and an integration check cannot prove that arbitrary program code is classical or that it never draws on hidden embedded knowledge. The rule is part of the research instructions. Frozen source and artifact inspection support audit. Runtime networking and API access are disabled even if a submission attempts them.

## Extending the environment

The research loop depends on a tool mediator, checkpointable sandbox, evaluator callback, and ledger. To add another environment, supply an environment adapter with instructions, a version, submission validation, schedules, match evaluation and summarization. Replace the public SDK in the research image with that environment's development package. The default configuration and spectator renderer are Frontier-specific. An alternative environment should supply its own rule parser and renderer when its replay schema differs.

## Troubleshooting and verification

- **Missing Docker socket or daemon**. Launch Docker Desktop and wait for `docker info` to report a Linux server. Build both images with `./launch build`. On Linux give your trusted user legitimate access to the Docker daemon.
- **Image disappeared**. Restore the recorded Docker image IDs from your saved images. A new build may differ even from identical source if upstream package versions changed.
- **No validated submission**. Inspect the research tools and candidate errors in the archive. The tournament requires a valid frozen artifact for every seat. A prior valid version is retained if subsequent attempts fail.
- **Paused or interrupted**. Use the dashboard's active controls or resume the selected archive. An API call persisted as ambiguous is charged its reservation and never resent automatically.
- **Budget exhaustion before useful work**. Check the model's reservation bound and output cap. Live research still requires explicit spending authorization.
- **Verification**. Run `python -m unittest discover -s tests -v` with local loopback access. Set `DELTA_DOCKER_TESTS=1` to include defensive probes. For automated browser acceptance install `.[browser-test]` and a Chromium binary, then run `PYTHONPATH=. python scripts/browser_check.py`. Pass `--chrome /path/to/Chrome` when using an existing browser binary. Run `PYTHONPATH=. python scripts/balance.py` to repeat the trusted reference matrix.

### Auditing a completed generation

From the trusted project checkout, run
`PYTHONPATH=. python scripts/audit_generation.py /path/to/archive --generation 1 --verify`.
The verifier checks the ledger ceiling, usage reconciliation, common research instructions,
frozen artifact hashes, scenario seat rotations, complete match trajectories, and absence
of spending in a later generation. Its output excludes seeds, prompts, and strategy source.
Optionally use `--watch 20 --signal-log /private/path/monitor.jsonl` during a run to capture
periodic resource, activity, and budget snapshots. Keep that log in the private archive.
