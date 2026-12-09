# Public release checklist

Project Delta's source, aggregate results, figures, and mock screenshots can be reviewed from a clean checkout. The original experiment archive remains administrator-local.

## History and privacy audit

The audit covered all commits reachable from the branches and tag, plus a local blob check that included unreachable objects. Gitleaks 8.30.1 reported no leaks. A local comparison checked blobs for the configured API key, credential signatures, and all 84 exact feedback, held-out, and cross-generation scenario values. Neither the values nor the key were emitted. A filename inventory found no tracked credentials, environment files, SQLite ledgers, private seed banks, workspace snapshots, or raw research journals.

The tracked manifests contain archive identifiers, content hashes, and relative artifact references. The published plots and tables are derived aggregates. The screenshots come from a separate zero-spend mock run and have no embedded text metadata. The GitHub repository was private at review and hosted no release assets or Actions artifacts.

**Before publishing, decide whether to expose the historical author address.** Earlier author and committer records and the annotated V1 tag contain a personal email. Portfolio commits use the account's GitHub noreply address. Changing the GitHub email setting only affects future commits. The simplest privacy-preserving option is to publish a separate, reviewed snapshot with a fresh history and keep this repository as the private provenance record. If preserving the existing history in public is important, explicitly review the address and the consequences of changing history, including historical tags and clones.

## Dependency licenses

The review used installed Python metadata from the locked host environment and the verified research container, alongside upstream license notices. The repository distributes source and documentation. Users build their own local images.

| Component | Use | Upstream license or notices |
|---|---|---|
| OpenAI Python SDK | Trusted API client | Apache-2.0. [Upstream license](https://github.com/openai/openai-python/blob/main/LICENSE) |
| NumPy, SciPy, pandas, scikit-learn | Research sandbox and analysis | BSD-3-Clause at the projects' core. Wheels may bundle components with separate notices. [NumPy license](https://numpy.org/doc/stable/license.html) |
| Matplotlib | Figures and research sandbox | PSF-derived agreement and bundled notices. [Matplotlib license](https://matplotlib.org/stable/project/license.html) |
| Playwright Python | Optional dashboard acceptance test | Apache-2.0. The browser has its own notices. [Playwright license](https://github.com/microsoft/playwright-python/blob/main/LICENSE) |
| Python, Debian packages and Git | Local sandbox base and tools | Python uses the PSF licenses. Debian package terms vary. Git uses GPLv2 terms. Inspect notices in the exact image before redistributing it. [Python license](https://docs.python.org/3/license.html) |

Transitive packages in the locked host install include MIT, BSD, Apache, PSF and MPL terms, including certifi and tqdm notices. Binary wheels and Docker images warrant a separate notice inventory before distribution. Preserve applicable attribution and license files if vendoring or publishing binaries. The lockfile and Dockerfile record dependency selections.

**Recommended project license: MIT** for original code and documentation, subject to the owner confirming rights and approving the copyright notice. It is a straightforward permissive choice for reuse and portfolio review. Third-party packages retain their own terms. The owner should decide separately whether the project license will also cover screenshots and generated figures. No project license has been granted by this recommendation. [MIT license text](https://opensource.org/license/mit)

## Clean-checkout validation

Verified on Apple Silicon with macOS 27.0.1, Python 3.12.12, and Docker Engine 29.10.1. A fresh Git clone with an empty environment installed locked dependencies and built both Docker images. `./launch dry` against a new local archive completed two generations, two frozen manifests, three matches, and 56 mock requests with zero cost. All 34 unit tests passed, including the opt-in Docker checks. The browser acceptance run exercised authorization gating, duplicate launch protection, pause and resume, stop and recovery, replay, source inspection, disconnect recovery, and a frozen comparison. The screenshots came from that browser fixture.

Run the same browser path using the optional test dependencies:

```sh
uv sync --locked --extra browser-test
uv run --no-sync playwright install chromium
PYTHONPATH=. .venv/bin/python scripts/browser_check.py
```

The clean checkout reproduces the mock lifecycle and exposes all published analyses and figures. Exact paid-experiment replay requires the private plans, original frozen bundles, and recorded runtime images. The local research sandbox is defense in depth. Public release should describe it as a local experimental tool. Hosting it for arbitrary users would require separate security review and operational controls.
