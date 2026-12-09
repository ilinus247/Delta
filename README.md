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

Set `OPENAI_API_KEY` in the trusted shell or inject it from your preferred secret manager before launching. The dashboard requires the phrase shown next to its paid start button. Starts and restarts after server exits require fresh authorization. In-process resume after pause uses the authorization already given. Dry runs require neither a key nor spending authorization.

The default is GPT-6 Luna, four researchers, three generations, $2 per researcher per generation, and $24 globally. Model options are limited to the verified pricing table. The trusted harness uses the Responses API with local function tools, explicit reasoning and output settings, one request per reservation, and SDK retries disabled. The budget charges reported tokens at conservative prices and holds the full reservation when an outcome is ambiguous, including rate-limit failures. No discounts are needed for the safety bound. GPT-6.1 Terra's full-context worst-case reservation can exceed the default per-agent cap. Select Luna or explicitly configure a higher cap. Review pricing when updating the allowlist. [OpenAI Responses API](https://developers.openai.com/api/reference/python/resources/responses/methods/create), [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

## Project guide

- [The Frontier rules and strategy SDK](docs/FRONTIER.md)
- [Architecture, evaluation, security, and troubleshooting](docs/OPERATIONS.md)
- [Environment balance evidence](docs/BALANCE.md)
- [Implementation and verification status](IMPLEMENTATION_STATUS.md)
