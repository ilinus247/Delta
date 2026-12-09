#!/usr/bin/env sh
# Run the V1 comparison locally, then produce its report. Publication is opt-in.
set -eu
cd "$(dirname "$0")/.."

case "${1-}" in
  "") publish=no ;;
  --publish) publish=yes ;;
  *) echo 'Usage: ./scripts/complete_v1.sh [--publish]' >&2; exit 2 ;;
esac

export PYTHONPATH=.
runtime=.venv/bin/python
if [ "$publish" = yes ]; then
  [ "$(git branch --show-current)" = main ] || { echo 'Publish from main.' >&2; exit 1; }
  launch_commit="$(git rev-parse HEAD)"
fi

output="$("$runtime" -c 'from delta.experiment import default_data; from scripts.cross_generation import ARCHIVE_ID; print(default_data()/f"{ARCHIVE_ID}-v1-closeout")')"
export DELTA_V1_OUTPUT="$output"
mkdir -p "$output"
export MPLCONFIGDIR="$output/matplotlib-cache"

"$runtime" scripts/cross_generation.py --output "$output"
"$runtime" scripts/closeout_v1.py --comparison "$output"

# Preserve the exact index IDs in a portable, local export with explicit tags.
if [ ! -f "$output/runtime-images.tar" ]; then
  for target in research strategy; do
    image="$("$runtime" -c 'import json,sys; print(json.load(open(sys.argv[1]))["images"][sys.argv[2]])' "$output/plan.json" "$target")"
    docker image tag "$image" "project-delta-$target:v1-archive"
  done
  docker image save -o "$output/runtime-images.tmp" project-delta-research:v1-archive project-delta-strategy:v1-archive
  mv "$output/runtime-images.tmp" "$output/runtime-images.tar"
fi

PYTHONPATH=scripts:. "$runtime" - <<'PY'
import json
import os
import tarfile
from pathlib import Path

from closeout_v1 import update
from delta.tournament import save
from generate_generation_report import digest

directory=Path(os.environ["DELTA_V1_OUTPUT"])
plan=json.loads((directory/"plan.json").read_text())
with tarfile.open(directory/"runtime-images.tar") as images:
    index=json.load(images.extractfile("index.json"))
assert set(plan["images"].values())<={item["digest"] for item in index["manifests"]}
seeds={str(seed).encode() for seed in plan["seeds"]}
for file in Path("research/cross-generation").rglob("*"):
    if file.is_file():
        payload=file.read_bytes()
        assert not any(seed in payload for seed in seeds), file
summary=json.loads((directory/"summary.json").read_text())
assert summary["matches"]==320 and summary["scenarios"]==16
manifest=Path("research/cross-generation/manifest.json")
data=json.loads(manifest.read_text())
data["runtime_image_export"]={"file":"runtime-images.tar","sha256":digest(directory/"runtime-images.tar")}
save(manifest,data)
study="The sealed comparison completed all 320 matches across 16 independent scenarios. See the [paired study]"
update(Path("research/REPORT.md"),study+"(cross-generation/REPORT.md) for version effects and adjusted intervals.")
update(Path("IMPLEMENTATION_STATUS.md"),study+"(research/cross-generation/REPORT.md). The private archive retains match results, trajectories, frozen-source copies and the exact Docker image export.")
PY

if [ "$publish" = yes ]; then
  [ "$(git rev-parse HEAD)" = "$launch_commit" ] || { echo 'HEAD changed during evaluation. Review the generated files before publishing.' >&2; exit 1; }
  git add IMPLEMENTATION_STATUS.md research/REPORT.md research/cross-generation/REPORT.md research/cross-generation/manifest.json research/cross-generation/figures/matched-effects.png research/cross-generation/figures/matched-effects.svg
  git diff --cached --check -- IMPLEMENTATION_STATUS.md research/REPORT.md research/cross-generation
  if ! git diff --cached --quiet -- IMPLEMENTATION_STATUS.md research/REPORT.md research/cross-generation; then
    git commit --only -m 'Close Project Delta V1 with verified paired results' -- IMPLEMENTATION_STATUS.md research/REPORT.md research/cross-generation
  fi
  if git rev-parse -q --verify refs/tags/v1.0.0 >/dev/null; then
    [ "$(git rev-parse 'v1.0.0^{commit}')" = "$(git rev-parse HEAD)" ] || { echo 'Existing v1.0.0 points elsewhere.' >&2; exit 1; }
  else
    git tag -a v1.0.0 -m 'Project Delta V1: held-out final and matched frozen policy evaluation'
  fi
  git push --atomic origin main refs/tags/v1.0.0
fi
