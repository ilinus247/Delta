# Project Delta

**A local research platform for testing whether independent language-model agents can discover stronger classical strategies through experimentation and competitive feedback.**

Four GPT-6 Luna researchers received the same tools, rules, and budgets. Each could write code, run simulations, reject variants, and decide when to submit. Frozen Python strategies competed in **The Frontier**, a partially observable economic game in which four organizations extract resources, manage fleets, and trade at shared markets. Tournament matches ran without model inference.

The completed V1 study includes three research generations, 144 feedback matches, a 128-match held-out final, and 320 matched cross-generation matches. Total settled API spending was **$0.915** including the live smoke test. The held-out final and matched comparison used no API calls.

## What the experiment found

In the held-out final, **Agent 1** led by mean terminal net worth. The final used 32 scenarios that had not appeared in feedback, with four starting-position rotations per scenario.

| Agent | Mean net worth, credits | 95% scenario-cluster interval | First places |
|---|---:|---:|---:|
| Agent 1 | 10,587 | 9,438–11,698 | 61/128 |
| Agent 3 | 7,831 | 6,722–8,955 | 47/128 |
| Agent 4 | 6,867 | 6,128–7,623 | 7/128 |
| Agent 2 | 6,608 | 5,984–7,235 | 13/128 |

The separate matched study substituted earlier and later frozen policies against **fixed opponents**, on **16 fresh scenarios** with **four rotations each**. It first averaged paired differences over rotations, then resampled the independent scenario clusters. The table uses Bonferroni-adjusted bootstrap intervals for the three primary comparisons.

| Frozen revision | Mean change, credits | Adjusted interval | Finding |
|---|---:|---:|---|
| Agent 2 · G1 → G2 | −60 | −349 to +195 | Inconclusive |
| Agent 3 · G1 → G2 | +788 | +338 to +1,304 | Improvement supported |
| Agent 3 · G2 → G3 | +1,702 | +867 to +2,582 | Improvement supported |

![Paired net-worth effects for three primary policy revisions and one exploratory contrast](research/cross-generation/figures/matched-effects.png)

The twelve submissions reduced to seven distinct runnable strategies. All four agents converged on deterministic routing and economic heuristics, with different choices about fleet growth, investment, and market selection. These findings describe one cohort in one synthetic environment. They cannot identify which code change caused a multi-change revision’s gain or establish a general relationship between research spending and performance. All scheduled outcomes, including runtime failures, remain in the primary analysis.

[Held-out report](research/final/REPORT.md) · [Matched study](research/cross-generation/REPORT.md) · [Scientific observations](research/OBSERVATIONS.md)

<details>
<summary>Held-out performance trajectories</summary>

![Matched scenario summaries for net worth, cash, worker count and cumulative revenue over 500 turns](research/final/figures/match-trajectories.png)

</details>

## How it works

```mermaid
flowchart LR
    Operator["Operator and loopback dashboard"] --> Host
    subgraph Host["Trusted local controller"]
        Research["Research harness and budget ledger"]
        Eval["Tournament scheduler and simulator"]
        Archive["Private archive: usage, freezes, results, replay"]
        Research -->|"validate and freeze"| Eval
        Eval -->|"seat-scoped feedback"| Research
        Research --> Archive
        Eval --> Archive
    end
    Research <-->|"Responses API during paid research"| Model["OpenAI"]
    Research <-->|"mediated shell tools"| Work["Independent research containers: private workspace and public SDK"]
    Eval <-->|"legal observations and validated actions"| Match["Fresh isolated strategy containers"]
```

The trusted harness mediates model calls, tools, and budget reservations. Researchers use individual Docker sandboxes with no network access, restricted filesystem access, and resource limits. The evaluator exchanges JSON observations and actions with fresh strategy containers. The simulator owns hidden state, and the trusted dashboard reads archived data and replays locally. Docker isolates processes and data within the configured threat model. The project has not undergone a formal security audit. [Architecture and operations](docs/OPERATIONS.md) · [Game rules and strategy SDK](docs/FRONTIER.md)

## Dashboard

The screenshots below show a fresh **mock dry run**, with zero API spending.

![Arena dashboard showing the map, standings, a tile inspector, and an economic replay](docs/images/arena.png)

<details>
<summary>Research lab screenshot</summary>

![Research lab dashboard showing four isolated agents, execution budgets, token counters, and mock artifacts](docs/images/research-lab.png)

</details>

[Held-out net-worth, cash, fleet, and revenue trajectories](research/final/figures/match-trajectories.png)

## Run locally

Requirements are **Python 3.12 or newer**, [uv](https://docs.astral.sh/uv/), and a running Linux Docker engine such as Docker Desktop on macOS. From a clean checkout:

```sh
uv sync --locked
./launch build

delta_demo="$(mktemp -d)"
./launch dry --data "$delta_demo"
./launch --data "$delta_demo"
```

Open [localhost:8765](http://127.0.0.1:8765). The short dry run runs four mock researchers in Docker through two generations, freezes their submissions, runs feedback and held-out matches, and records replays. It requires no OpenAI credential. The CLI and dashboard hold an exclusive lease on the selected archive, so let the CLI exit before opening the dashboard against the same data.

To run the test suite with actual Docker isolation checks:

```sh
DELTA_DOCKER_TESTS=1 .venv/bin/python -m unittest discover -s tests -v
```

For paid operation, credential setup, authorization phrases, and recovery procedures, see the [operations guide](docs/OPERATIONS.md).

## Reproduce and inspect the study

- **From this checkout:** run the mock lifecycle above or regenerate the public reference-strategy balance matrix with `PYTHONPATH=. .venv/bin/python scripts/balance.py`.
- **Read the published evidence:** the [living report](research/REPORT.md) links all three generation reports, the held-out and matched analyses, figures, and manifests. [Methodology](research/METHODOLOGY.md) defines the experimental units, ranking rules, and uncertainty estimates.
- **With the original administrator archive:** reproduce computations from exact local match plans, frozen bundle hashes, and pinned Docker image IDs. Install plotting dependencies with `uv sync --locked --extra analysis`. The exact seeds, raw model responses, candidate bundles, and private replay data are required for exact reproduction and are kept outside the repository.

## License

The original code and documentation are available under the [MIT license](LICENSE). Published screenshots and research figures are outside its scope. Third-party dependencies retain their own terms. See the [dependency license review and release checklist](docs/PUBLIC_RELEASE.md).
