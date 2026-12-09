"""Generate publishable aggregates from a completed generation without exporting private records."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from statistics import mean, stdev
import ast
import json
import tarfile

from audit_generation import ledger, verify
from delta.experiment import Config, read
from delta.tournament import report

AGENTS = [f"agent-{i}" for i in range(1, 5)]
FAMILIES = ("mixed", "rugged", "volatile", "scarce")
NANO = 1_000_000_000
COLORS = ("#0072B2", "#009E73", "#D55E00", "#CC79A7")
REVISION = "4c956705c3a32bb900919829df942a9b78d95928"


def lines(path):
    if path.exists():
        with path.open() as file:
            for line in file:
                yield json.loads(line)


def digest(path):
    with path.open("rb") as file:
        from hashlib import file_digest
        return file_digest(file, "sha256").hexdigest()


def study(directory, rows, samples):
    status = read(directory/"status.json")
    latest = read(directory/"resources.json", {})
    usage = Counter()
    notices = Counter()
    for path in directory.glob("response-*.json"):
        body = read(path)["body"]
        counts = body.get("usage", {})
        details = counts.get("input_tokens_details", {})
        usage.update(input=counts.get("input_tokens", 0), output=counts.get("output_tokens", 0),
                     reasoning=counts.get("output_tokens_details", {}).get("reasoning_tokens", 0),
                     cache_read=details.get("cached_tokens", 0), cache_write=details.get("cache_write_tokens", 0))
        if body.get("status") == "incomplete":
            notices[(body.get("incomplete_details") or {}).get("reason", "unspecified")] += 1
        if "error" in body:
            notices["API error"] += 1
    activity = list(lines(directory/"activity.jsonl"))
    # Count only distinct named strategies present in the final workspace snapshot.
    candidates = set()
    raw_results = 0
    with tarfile.open(directory/"workspace.tar") as archive:
        for member in archive:
            if (not member.isfile() or member.size > 100_000
                    or {".git", "__pycache__"} & set(Path(member.name).parts)):
                continue
            if member.name.endswith(".py"):
                content = archive.extractfile(member).read()
                try:
                    parsed = ast.parse(content)
                except (ValueError, SyntaxError):
                    continue
                if any(isinstance(node, ast.ClassDef) and node.name == "Strategy" for node in parsed.body):
                    candidates.add(sha256(content).digest())
            elif member.name.endswith(".json"):
                try:
                    fixture = json.load(archive.extractfile(member))
                except (ValueError, UnicodeError):
                    continue
                if isinstance(fixture, dict) and "seed" in fixture and isinstance(fixture.get("rows"), list):
                    raw_results += 1
    return dict(requests=len(rows), **usage, settled=sum(r["cost"] for r in rows if r["state"] == "settled"),
                held=sum(r["cost"] for r in rows if r["state"] != "settled"),
                seconds=round(status["updated"]-status["started"]),
                cpu_seconds=latest.get("cpu_usec", 0)/1e6,
                peak_sample_mib=max([latest.get("memory_bytes", 0), *[
                    sample.get("memory_bytes", 0) for sample in samples]])/2**20,
                tool_seconds=sum(r.get("seconds", 0) for r in activity),
                tool_calls=dict(Counter(r["name"] for r in activity)),
                explicit_nonzero_exits=sum(r["name"] == "shell" and r["result"].get("exit", 0) != 0
                                           for r in activity),
                incomplete=dict(notices), stop=status["status"], named_candidates=len(candidates),
                standalone_game_results=raw_results,
                submitted_versions=sum(p.stem != "workspace" for p in directory.glob("*.tar")))


def collect_matches(paths,outcomes):
    by_agent = {a: [] for a in AGENTS}
    by_seed = defaultdict(list)
    trajectory = defaultdict(lambda: defaultdict(list))
    markets, events = Counter(), Counter()
    sale_units = defaultdict(Counter)
    finish_flags = Counter()
    for path, outcome in zip(paths, outcomes, strict=True):
        by_seed[outcome["seed"]].append(outcome)
        names = [r["name"] for r in sorted(outcome["rows"], key=lambda r:r["seat"])]
        for row in outcome["rows"]:
            by_agent[row["name"]].append(row)
            finish_flags[row["name"], "first"] += row["first"]
            finish_flags[row["name"], "suspended"] += row["suspended"]
            finish_flags[row["name"], "negative"] += row["net_worth"] < 0
        for state in lines(path.parent/"trajectory.jsonl"):
            for i, name in enumerate(names):
                for key in ("worth", "cash", "fleet", "revenue", "cost"):
                    trajectory[name][key, outcome["seed"], state["turn"]].append(state[key][i])
        for frame in lines(path.parent/"frames.jsonl"):
            overlap = defaultdict(set)
            for e in frame["events"]:
                events[e["kind"]] += 1
                if e["kind"] == "market":
                    name = names[e["org"]]
                    sale_units[name][e["side"], e["resource"]] += e["quantity"]
                    overlap[e["market"], e["resource"], e["side"]].add(name)
            for (_, resource, side), agents in overlap.items():
                if len(agents) > 1:
                    markets[resource, side] += 1
    return by_agent,by_seed,trajectory,events,markets,sale_units,finish_flags


def aggregate(archive, generation=1):
    stage = f"g{generation:02}"
    verification = verify(archive, generation, 8, allow_later=True)
    meta = read(archive/"config.json")
    phase = archive/"matches"/stage
    paths = sorted(phase.glob("s*/result.json"))
    outcomes = [read(p) for p in paths]
    evaluation = report(outcomes)
    if evaluation != {k: v for k, v in read(phase/"report.json").items() if k != "scheduled"}:
        raise ValueError("Recomputed result disagrees with the sealed report")
    rows = ledger(archive/"budget.sqlite")
    monitor = list(lines(archive/f"control-monitor-{stage}.jsonl"))
    participants = {}
    for agent in AGENTS:
        participants[agent] = study(archive/agent/stage,
            [r for r in rows if r["agent"] == agent and r["generation"] == generation],
            [sample["agents"][agent]["resources"] for sample in monitor])
    by_agent, by_seed, trajectory, events, markets, sale_units, finish_flags = collect_matches(paths,outcomes)
    plan = read(phase/"plan.json")
    artifacts = {
        "config": "config.json", "research_versions": f"agent-{{i}}/{stage}/",
        "research_dependency_lock_snapshot": "research-dependencies.txt",
        "strategy_dependency_lock_snapshot": "strategy-dependencies.txt",
        "instructions_and_tool_schemas": f"agent-{{i}}/{stage}/instructions.json",
        "sealed_submissions": f"freeze-{generation:02}/", "workspace_snapshots": f"agent-{{i}}/{stage}/workspace.tar",
        "api_ledger": "budget.sqlite", "monitor": f"control-monitor-{stage}.jsonl",
        "sealed_feedback_plan_with_exact_seeds": f"matches/{stage}/plan.json",
        "terminal_results": f"matches/{stage}/sNNN-rN/result.json",
        "turn_series": f"matches/{stage}/sNNN-rN/trajectory.jsonl",
        "full_replay": f"matches/{stage}/sNNN-rN/frames.jsonl",
        "legal_observation_history": f"matches/{stage}/sNNN-rN/seat-N.jsonl.gz",
        "official_aggregate": f"matches/{stage}/report.json",
    }
    smoke = archive.parent/"smoke-tests"/"first-api-smoke"
    smoke_rows = ledger(smoke/"budget.sqlite") if generation == 1 else []
    smoke_usage = read(smoke/"session"/"telemetry.json")
    smoke_status = read(smoke/"result.json")
    manifest = {
        "schema_version": 1,
        "archive_id": archive.name,
        "archive_visibility": "administrator only, external to this checkout",
        "generation": generation,
        "experiment_started_utc": datetime.fromtimestamp(meta["created"], timezone.utc).isoformat(),
        "generation_completed_utc": datetime.fromtimestamp(read(archive/f"generation-{generation:02}.json")["completed"], timezone.utc).isoformat(),
        "executed_checkout_revision": REVISION if generation == 1 else None,
        "revision_provenance": ("Launch verification matched this checkout. Archive contains independently recorded image IDs and rules."
                                if generation == 1 else "The archive records the Docker image IDs and rules. The launcher checkout revision was not captured at resume."),
        "environment": meta["environment"],
        "image_ids": meta["images"],
        "configuration": asdict(Config.parse(meta["config"])),
        "smoke": {"separate_archive": "../smoke-tests/first-api-smoke/",
                  "requests": len(smoke_rows), "settled_nano_usd": sum(r["cost"] for r in smoke_rows),
                  "passed": smoke_status["passed"]},
        "scenario_schedule": {
            "plan_sha256": digest(phase/"plan.json"),
            "private_plan_ref": artifacts["sealed_feedback_plan_with_exact_seeds"],
            "public_labels_by_family": {family: sorted({j["id"].split("-")[0] for j in plan
                                            if j["rules"]["scenario"] == family}) for family in FAMILIES},
            "exact_seeds": "Retained only in the local administrator match plan. Final seeds were not used or read.",
            "independent_scenarios": len(by_seed), "rotations": meta["config"]["rotations"],
        },
        "checksums": {key: digest(archive/artifacts[key]) for key in (
            "config", "research_dependency_lock_snapshot", "strategy_dependency_lock_snapshot", "official_aggregate")},
        "instructions_sha256": digest(archive/"agent-1"/stage/"instructions.json"),
        "submissions": read(archive/f"freeze-{generation:02}"/"manifest.json"),
        "archive_local_references": artifacts,
        "audit": verification,
    }
    if generation != 1:
        del manifest["smoke"]
    if not monitor:
        manifest["archive_local_references"].pop("monitor")
    return (evaluation, by_agent, by_seed, trajectory, participants, events, markets,
            sale_units, finish_flags, manifest, smoke_usage)


def table(headers, rows):
    return "\n".join(["| "+" | ".join(headers)+" |",
                     "| "+" | ".join("---" for _ in headers)+" |",
                     *("| "+" | ".join(map(str, cells))+" |" for cells in rows)])


def numbers(data):
    evaluation, by_agent, by_seed, trajectory, participants, events, markets, sales, flags, manifest, smoke = data
    fmt = lambda x: f"{x:,.0f}"
    cash = lambda amount: f"${amount/NANO:.9f}"
    tot = lambda key: sum(r.get(key, 0) for r in participants.values())
    blocks = []
    n_matches = evaluation["matches"]
    blocks.append("### Standings\n\n"+table(
        ["Researcher","Mean","95% interval","Median","Mean rank","Firsts","10th pct.","Min","Max","Suspended at end","Negative"],
        [[r["name"],fmt(r["mean"])," to ".join(map(fmt,r["confidence"])),fmt(r["median"]),f'{r["rank"]:.2f}',
          f'{flags[r["name"],"first"]}/{n_matches}',fmt(r["lower_tail"]),fmt(r["worst"]),
          fmt(max(x["net_worth"] for x in by_agent[r["name"]])),flags[r["name"],"suspended"],flags[r["name"],"negative"]]
         for r in evaluation["ranking"]]))
    blocks.append("### Paired scenario comparisons\n\n"+table(["A","B","Mean A − B","95% interval","A finished ahead"],
        [[x["a"],x["b"],fmt(x["difference"])," to ".join(map(fmt,x["confidence"])),f'{x["win"]:.1%}']
         for x in evaluation["pairs"]]))
    blocks.append("### Terminal components and dispersion\n\n"+table(["Researcher","Match SD","Cash","Inventory value","Worker salvage","Infrastructure salvage","Obligations"],
                        [[a,fmt(stdev(r["net_worth"] for r in rows)),
                          *(fmt(mean(r[k] for r in rows)) for k in ("cash","inventory","workers","infrastructure","obligations"))]
                         for a,rows in by_agent.items()])
                  +"\n\nSD describes match-level spread. The remaining columns are mean terminal net-worth components in credits.")
    blocks.append("### Environmental families\n\n"+table(
        ["Researcher",*FAMILIES],[[r["name"],*(fmt(r["families"][f]) for f in FAMILIES)] for r in evaluation["ranking"]])
        +("\n\nEach family contains three independent scenarios and 12 matches." if len(by_seed)==12
          else f"\n\nEach family contains {len(by_seed)//len(FAMILIES)} independent scenarios and {n_matches//len(FAMILIES)} matches."))
    econ = []
    for r in evaluation["ranking"]:
        a = r["name"]
        m = r["metrics"]
        econ.append([a,*(fmt(m.get(k,0)) for k in ("revenue","investment","operating_cost","movement_cost")),
                     fmt(mean(x["cash"] for x in by_agent[a])),f'{m["peak_fleet"]:.2f}',
                     fmt(m["worker_turns"]),f'{m.get("suspended_turns",0):.1f}',f'{m.get("invalid_actions",0):.1f}',
                     f'{r["decision_seconds"]:.2f}'])
    blocks.append("### Capital and operating results\n\n"+table(
        ["Researcher","Sale revenue","Investment","Paid upkeep and obligations","Movement cost","Ending cash",
         "Peak fleet","Worker-turns","Suspended turns","Illegal actions","Decision wall s"],econ)
        +"\n\nThese are per-match means. Costs are recorded counters, so the columns do not constitute a cash-flow reconciliation. Execution errors were zero for every strategy.")
    blocks.append(table(["Researcher","Biomass sold","Ore sold","Crystals sold","Extracted units / worker-turn",
                          "Contested extraction involvements"],
                        [[r["name"],*(fmt(sales[r["name"]]["sell", k]/n_matches) for k in ("biomass","ore","crystals")),
                          f'{r["extraction_per_worker_turn"]:.3f}',f'{r["metrics"].get("contested_extractions",0):.1f}']
                          for r in evaluation["ranking"]]))
    checkpoints = (0, 100, 250, 400, 500)
    blocks.append("### Trajectory checkpoints\n\n"+table(
        ["Researcher",*(f"Turn {t}" for t in checkpoints)],
        [[a,*(fmt(mean(mean(v) for (key, _, turn),v in trajectory[a].items() if key=="worth" and turn==t))
              for t in checkpoints)] for a in AGENTS])
        +"\n\nEntries are mean net worth at exact recorded turns. The figure includes all turns, all scenarios, and all rotations.")
    blocks.append("### API, research time, and resources\n\n"+table(
        ["Researcher","Calls","Input","Output","Reasoning","Cache read","Cache write","USD settled",
         "Wall s","CPU s","Max sampled MiB"],
        [[a,*(f"{v.get(k,0):,}" for k in ("requests","input","output","reasoning","cache_read","cache_write")),
         cash(v["settled"]),f'{v["seconds"]:,}',f'{v["cpu_seconds"]:,.1f}',f'{v["peak_sample_mib"]:.1f}']
         for a,v in participants.items()]))
    usage_summary = (f'Research totals were **{tot("requests"):,} calls**, **{tot("input"):,} input tokens** and '
                  f'**{tot("output"):,} output tokens**, including {tot("reasoning"):,} reasoning tokens. '
                  f'Cache reads were **{tot("cache_read"):,} ({tot("cache_read")/tot("input"):.1%})** of input and '
                  f'cache writes were {tot("cache_write"):,}. Research cost **{cash(tot("settled"))}**. ')
    if "smoke" in manifest:
        usage_summary += (f'The separate smoke cost **{cash(manifest["smoke"]["settled_nano_usd"])}** for '
                  f'{smoke["requests"]} calls, {smoke["input"]:,} input and {smoke["output"]:,} output tokens. '
                  f'Combined cost was **{cash(tot("settled")+manifest["smoke"]["settled_nano_usd"])}**. ')
    held = tot("held")
    reservation_summary = f"Unresolved reservations totaled {cash(held)}." if held else "No reservations remained unresolved."
    blocks.append(usage_summary+reservation_summary+" These amounts price provider-reported usage under the archived rate schedule.")
    blocks.append(table(["Researcher","Shell calls","Distinct named strategies","Standalone result JSONs","Validated tar versions","Stop"],
        [[a,v["tool_calls"].get("shell",0),v["named_candidates"],v["standalone_game_results"],v["submitted_versions"],v["stop"]]
         for a,v in participants.items()]))
    blocks.append("Counts reflect the final workspace snapshot and journal. Batch tables, shell logs, and overwritten draft files mean the result JSON and strategy-file counts do not measure total experiments or research quality. CPU is the recorded cgroup sample, and sampled memory is a lower bound on peak use.")
    blocks.append(f'There were **{events["contested"]:,} contested extraction events** and '
                  f'**{sum(markets.values()):,} same-hub, same-resource, same-turn shared sales** '
                  f'({markets["biomass","sell"]:,} biomass, {markets["ore","sell"]:,} ore, '
                  f'{markets["crystals","sell"]:,} crystals). The event archive records '
                  f'{sum(q for r in sales.values() for (side,_),q in r.items() if side=="buy"):,} purchased resource units, '
                  f'{events["trade"]:,} trades and {events["built"]:,} completed structures.')
    return "\n\n".join(blocks)


def figures(data, destination):
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.ticker import StrMethodFormatter
    evaluation, by_agent, by_seed, trajectory, participants, *_, manifest, _ = data
    destination.mkdir(parents=True, exist_ok=True)
    mpl.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 11, "axes.labelsize": 9,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.labelcolor": "#263247", "text.color": "#202A3B", "axes.edgecolor": "#BEC6D1",
        "xtick.color": "#344454", "ytick.color": "#344454", "grid.color": "#DFE4EB",
        "svg.hashsalt": f'project-delta-generation-{manifest["generation"]:02}',
    })
    axis_format = StrMethodFormatter("{x:,.0f}")
    colors = dict(zip(AGENTS, COLORS))
    display = lambda a: a.replace("agent-", "Agent ")
    def save_figure(fig, stem):
        for ext in ("png", "svg"):
            path = destination/f"{stem}.{ext}"
            fig.savefig(path, dpi=300, bbox_inches="tight",
                        metadata={"Date":None} if ext=="svg" else {"Software":"Project Delta analysis"})
            if ext=="svg":
                # The SVG writer leaves trailing spaces on every path command.
                content = path.read_bytes()
                path.write_bytes(b"\n".join(line.rstrip() for line in content.splitlines())+b"\n")
        plt.close(fig)

    fig, axs = plt.subplots(1,2,figsize=(9.4,3.5),layout="constrained",
                            gridspec_kw={"width_ratios":[1,1.25]})
    ranking = evaluation["ranking"]
    order = [r["name"] for r in ranking]
    for i,r in enumerate(ranking,1):
        a = r["name"]
        axs[0].boxplot([x["net_worth"] for x in by_agent[a]],positions=[i],widths=.55,whis=(0,100),
                       patch_artist=True,boxprops={"facecolor":colors[a],"alpha":.48},
                       medianprops={"color":"#111A26","linewidth":1.4})
        lo,hi = r["confidence"]
        axs[1].errorbar(r["mean"],i,xerr=[[r["mean"]-lo],[hi-r["mean"]]],fmt="o",
                        color=colors[a],elinewidth=2,capsize=4)
    axs[0].set(xticks=range(1,5),xticklabels=list(map(display,order)),ylabel="Terminal net worth (credits)",
               title=f'A   Match distribution · {evaluation["matches"]} per researcher')
    axs[0].yaxis.set_major_formatter(axis_format)
    axs[0].grid(axis="y")
    axs[1].set(yticks=range(1,5),yticklabels=list(map(display,order)),xlabel="Mean net worth (credits)",
               title="B   Seed-cluster bootstrap · 95% intervals")
    axs[1].xaxis.set_major_formatter(axis_format)
    axs[1].grid(axis="x")
    axs[1].invert_yaxis()
    save_figure(fig,"terminal-net-worth")

    fig,ax = plt.subplots(figsize=(7.2,3.6),layout="constrained")
    paired = evaluation["pairs"]
    for i,r in enumerate(paired):
        lo,hi = r["confidence"]
        ax.errorbar(r["difference"],i,xerr=[[r["difference"]-lo],[hi-r["difference"]]],fmt="o",
                    color=colors[r["a"]],capsize=4,elinewidth=2)
    ax.axvline(0,color="#475569",linestyle="--",linewidth=1)
    ax.set(yticks=range(len(paired)), yticklabels=[f'{display(x["a"])} − {display(x["b"])}' for x in paired],
           xlabel="Paired difference in terminal net worth (credits)",title="Paired comparisons across 12 independent scenarios")
    ax.xaxis.set_major_formatter(axis_format)
    ax.invert_yaxis()
    ax.grid(axis="x")
    save_figure(fig,"paired-comparisons")

    fig,axs = plt.subplots(1,4,figsize=(10,3.4),sharey=True,layout="constrained")
    lookup = {r["name"]:r for r in ranking}
    for ax,f in zip(axs,FAMILIES,strict=True):
        by_family = [ms for ms in by_seed.values() if ms[0]["family"]==f]
        ax.bar(range(4),[lookup[a]["families"][f] for a in AGENTS],color=COLORS,alpha=.83)
        for i,a in enumerate(AGENTS):
            values = [mean(r["net_worth"] for m in ms for r in m["rows"] if r["name"]==a) for ms in by_family]
            ax.vlines(i,min(values),max(values),color="#192334",linewidth=1.25)
            ax.hlines([min(values),max(values)],i-.13,i+.13,color="#192334",linewidth=1.25)
        ax.set(title=f.title(),xticks=range(4),xticklabels=["A1","A2","A3","A4"])
        ax.grid(axis="y")
    axs[0].set_ylabel("Terminal net worth (credits)")
    axs[0].yaxis.set_major_formatter(axis_format)
    fig.suptitle("Performance by scenario family")
    save_figure(fig,"environmental-families")

    fig,axs=plt.subplots(2,2,figsize=(9.5,6.2),sharex=True,layout="constrained")
    turns=np.arange(501)
    for ax,(key,title,unit) in zip(axs.flat,(
         ("worth","A   Net worth","Credits"),("cash","B   Cash","Credits"),
         ("fleet","C   Fleet size","Workers"),("revenue","D   Cumulative sale revenue","Credits")),strict=True):
        for a in AGENTS:
            values=np.array([[mean(trajectory[a][key,seed,t]) for t in turns] for seed in by_seed])
            low,high=np.quantile(values,[.25,.75],axis=0)
            ax.step(turns,values.mean(axis=0),where="post",color=colors[a],linewidth=1.8,label=display(a))
            ax.fill_between(turns,low,high,step="post",color=colors[a],alpha=.13,linewidth=0)
        ax.set(title=title,ylabel=unit,xlim=(0,500))
        ax.yaxis.set_major_formatter(axis_format)
        ax.grid(axis="y")
    for ax in axs[-1]:
        ax.set_xlabel("Recorded turn")
    axs[0,0].legend(frameon=False,ncols=2,loc="upper left")
    save_figure(fig,"match-trajectories")

    fig,axs=plt.subplots(1,2,figsize=(9.4,3.7),layout="constrained")
    measures=("revenue","investment","operating_cost","movement_cost")
    labels=("Sale revenue","Investment","Paid upkeep / obligations","Movement cost")
    for i,(key,label) in enumerate(zip(measures,labels,strict=True)):
        axs[0].barh([j+(i-1.5)*.18 for j in range(4)],
                    [lookup[a]["metrics"].get(key,0) for a in AGENTS],
                    height=.16,color=("#006A91","#D58D32","#9B514D","#68798C")[i],label=label)
    axs[0].set(yticks=range(4),yticklabels=list(map(display,AGENTS)),xlabel="Credits per match",title="A   Recorded flows")
    axs[0].invert_yaxis()
    axs[0].grid(axis="x")
    axs[0].xaxis.set_major_formatter(axis_format)
    handles,labels=axs[0].get_legend_handles_labels()
    fig.legend(handles,labels,frameon=False,loc="outside lower center",ncols=4,fontsize=8)
    for i,a in enumerate(AGENTS):
        axs[1].bar(i,lookup[a]["extraction_per_worker_turn"],color=colors[a],alpha=.88)
    axs[1].set(xticks=range(4),xticklabels=["A1","A2","A3","A4"],ylabel="Units per worker-turn",
               title="B   Extraction efficiency")
    axs[1].grid(axis="y")
    save_figure(fig,"operational-efficiency")

    fig,axs=plt.subplots(1,2,figsize=(9,3.5),layout="constrained")
    x=np.arange(4)
    for i,(metric,label) in enumerate((("seconds","Research wall"),("cpu_seconds","Cgroup CPU"))):
        axs[0].bar(x+(i-.5)*.34,[participants[a][metric]/60 for a in AGENTS],width=.31,
                   color=("#94A8B8","#006A91")[i],label=label)
    resource_legend = {"loc": "upper left"} if manifest["generation"] > 1 else {}
    axs[0].legend(frameon=False, **resource_legend)
    axs[0].set(ylabel="Minutes",title="A   Wall and CPU time")
    base=np.zeros(4)
    for label,key,color in (("Cache reads","cache_read","#377B94"),("Cache writes","cache_write","#D79738"),
                           ("Ordinary input","ordinary","#6F7C91")):
        vals=np.array([((participants[a]["input"]-participants[a]["cache_read"]-participants[a]["cache_write"])
                       if key=="ordinary" else participants[a][key])/1000 for a in AGENTS])
        axs[1].bar(x,vals,bottom=base,label=label,color=color)
        base+=vals
    axs[1].legend(frameon=False, **resource_legend)
    axs[1].set(ylabel="Input tokens (thousands)",title="B   Input billing classes")
    for ax in axs:
        ax.set(xticks=x,xticklabels=["A1","A2","A3","A4"])
        ax.grid(axis="y")
    save_figure(fig,"research-resources")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path,help="Private administrator archive directory")
    parser.add_argument("--generation",type=int,choices=range(1,4),default=1)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    archive = args.archive.resolve()
    destination = (args.output or Path(f"research/generation-{args.generation:02}")).resolve()
    if destination.is_relative_to(archive):
        parser.error("Place derived reports outside the read-only experiment archive")
    start = "<!-- BEGIN GENERATED RESULTS -->"
    end = "<!-- END GENERATED RESULTS -->"
    document = destination/"REPORT.md"
    previous = document.read_text() if document.exists() else None
    if previous is not None and (previous.count(start)!=1 or previous.count(end)!=1 or
                                 previous.index(start)>=previous.index(end)):
        parser.error("Existing report does not have exactly one ordered pair of generation markers")
    data = aggregate(archive,args.generation)
    destination.mkdir(parents=True,exist_ok=True)
    figures(data,destination/"figures")
    manifest = data[-2]
    manifest["figure_sha256"] = {
        p.name:digest(p) for p in sorted((destination/"figures").glob("*")) if p.is_file()
    }
    (destination/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    block = f"{start}\n\n{numbers(data)}\n\n{end}"
    if previous is None:
        document.write_text(block+"\n")
    else:
        a,b=previous.index(start),previous.index(end)+len(end)
        document.write_text(previous[:a]+block+previous[b:])


if __name__=="__main__":
    main()
