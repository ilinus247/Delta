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
