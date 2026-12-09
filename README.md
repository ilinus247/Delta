# Project Delta

Project Delta runs isolated autonomous algorithm research and competitions on your computer. The Frontier is a four-organization spatial economy. Researchers use OpenAI during development. Frozen Python competitors act on JSON observations inside separate containers during matches.

## Launch

Use Python 3.12 or newer and a running Docker Desktop installation or Linux Docker Engine with default seccomp and cgroup limits. The launch script uses the repository's `.venv` when present.

```sh
uv sync
./launch build
./launch
```

Open [the local spectator dashboard](http://127.0.0.1:8765). Start a dry run from **Experiment** or use **Load short dry-run settings** for four researchers, two generations, 40-turn matches, feedback, and one held-out match.

```sh
./launch dry
```

The CLI and dashboard take an exclusive lease on the same archive directory. Stop the dashboard before starting the CLI dry run against that directory. Launch the dashboard again to inspect the archive. Use `--data /path/to/archive` for an alternate location and `--port` for an alternate dashboard port. The default archive is `~/Library/Application Support/Project Delta` on macOS or `$XDG_STATE_HOME/project-delta` on Linux, with `~/.local/state` as the Linux fallback. Keep paid-run archives on a trusted local filesystem outside synchronized directories.

## Paid research

Run `./launch configure-key` in a local terminal. Input is hidden, and the key is
stored in a user-only file outside the repository and experiment archives. A key provided
through `OPENAI_API_KEY` in the trusted dashboard process takes precedence.

Use the default experiment configuration with four GPT-6 Luna researchers, high
reasoning, three generations, $2 per researcher per generation and a $24 lifetime
research cap. Source sharing is disabled, and the final held-out evaluation is enabled.
In **Experiment**, type `AUTHORIZE SMOKE AND GENERATION 1` and choose **Run live smoke
and generation 1**. This authorizes the separate $0.25 smoke allocation and at most
$8 for generation 1. A passed smoke automatically starts the four fresh researchers.
After the generation 1 tournament, the app archives its results and waits for explicit
authorization. To proceed, select the paid archive, type `AUTHORIZE GENERATION 2`
and choose **Resume selected archive**. Use the indicated generation number when
recovering an interrupted paid run or approving generation 3.

For API accounting, generation gates, model details, and smoke criteria, see
[Operations](docs/OPERATIONS.md#first-live-experiment). [Official GPT-6 Luna documentation](https://developers.openai.com/api/docs/models/gpt-6-luna)

## Project guide

- [The Frontier rules and strategy SDK](docs/FRONTIER.md)
- [Architecture, evaluation, security, and troubleshooting](docs/OPERATIONS.md)
- [Environment balance evidence](docs/BALANCE.md)
- [Implementation and verification status](IMPLEMENTATION_STATUS.md)
