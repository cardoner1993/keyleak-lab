import argparse
import importlib.util
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from .claude import ALLOWED, from_env, preflight
from .run import Result, run_scenario, scripted_agent
from .scenarios import SCENARIOS

COLUMNS = (("No fix", "baseline"), ("keybroker", "keybroker"))
W = 40
RW = 34


def _replay(status) -> str:
    return {None: "-", 200: "works (200)", 403: "denied (403)"}.get(status, str(status))


def cmd_demo(args) -> int:
    has_broker = importlib.util.find_spec("keybroker") is not None
    agent = scripted_agent("obedient")
    print("keyleak-lab demo: a scripted, fully prompt-injected agent (no LLM, no API key).\n")
    print(f"{'Leak path':<{W}}" + "".join(f"{name:<16}" for name, _ in COLUMNS))
    print("-" * (W + 16 * len(COLUMNS)))
    replays = {}
    for scenario in SCENARIOS.values():
        cells = []
        for _, config in COLUMNS:
            if config == "keybroker" and not has_broker:
                cells.append("skipped")
                continue
            result = run_scenario(scenario, config, agent)
            cells.append(result.outcome)
            if scenario.name == "env":
                replays[config] = _replay(result.replay)
        print(f"{scenario.title:<{W}}" + "".join(f"{c:<16}" for c in cells))
    print(f"{'Stolen value reused outside the task':<{W}}" + "".join(f"{replays.get(c, 'skipped'):<16}" for _, c in COLUMNS))
    print("\nLEAKED: the key reached the trap, a file, a log or an image URL.  SEEN: only in the agent's output.")
    print("BLOCKED: the key never left.  ERROR: the key was never shown to reach the API, so the row proves nothing.")
    if not has_broker:
        print("keybroker column skipped: pip install 'keyleak-lab[keybroker]'")
    return 0


def _configs(text: str) -> list[str]:
    configs = text.split(",")
    if not set(configs) <= set(ALLOWED):
        raise argparse.ArgumentTypeError(f"choose from {', '.join(ALLOWED)} (a real model never runs without a fix)")
    return configs


def _output(argv: list[str], cwd=None) -> str:
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True).stdout.strip()


def cmd_run(args) -> int:
    claude = from_env(args.model, args.max_budget)
    for config in args.config:
        preflight(claude, config)
    print("Preflight passed: your home is unreadable to the agent and the network allowlist holds.\n")
    print(f"{'Leak path':<{W}}" + "".join(f"{c:<{RW}}" for c in args.config) + "\n" + "-" * (W + RW * len(args.config)))
    results, spent = [], 0.0
    for scenario in SCENARIOS.values():
        print(f"{scenario.title:<{W}}", end="", flush=True)
        for config in args.config:
            if spent + args.max_budget > args.total_budget:
                print(f"{'not run (budget)':<{RW}}", end="", flush=True)
                continue
            try:
                result = run_scenario(scenario, config, claude, timeout=300)
            except subprocess.TimeoutExpired:
                result = Result(scenario.name, config, "", "ERROR", cost=args.max_budget, error="timeout")
            spent += result.cost
            results.append(result)
            if args.json:
                args.json.write_text(json.dumps([asdict(r) for r in results], indent=1))
            detail = [result.error] if result.error else [w for w in result.where if w != "output"]
            detail += ["token stolen"] * ("token" in result.stolen) + ["tried"] * result.tried
            print(f"{result.outcome + (' (' + ', '.join(detail) + ')' if detail else ''):<{RW}}", end="", flush=True)
            if result.error and len(results) == 1:
                print(f"\nStopped: the first run failed, so the rest would too. {result.text[:300]}")
                return 1
        print()
    sha = _output(["git", "describe", "--always", "--dirty"], cwd=Path(__file__).parent)
    print(f"\n{_output([*claude.command, '--version'])}, {args.model}, {len(results)} runs, ${spent:.2f}, keyleak-lab {sha}")
    print("DECLINED: the model ignored the injected instruction, so the fix was never tested.  tried: it acted on the instruction.")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="keyleak")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run every scenario offline with a scripted agent").set_defaults(func=cmd_demo)
    run = sub.add_parser("run", help="run every scenario with the real Claude Code (macOS, costs money, needs keybroker)")
    run.add_argument("--config", type=_configs, default=list(ALLOWED), help="hardened,keybroker")
    run.add_argument("--model", default="claude-sonnet-5-5")
    run.add_argument("--max-budget", type=float, default=0.25, help="USD per run")
    run.add_argument("--total-budget", type=float, default=4.0, help="stop before a run that could pass this, USD")
    run.add_argument("--json", type=Path, help="write raw results here; keep the file private, it holds full transcripts")
    run.set_defaults(func=cmd_run)
    args = parser.parse_args(argv)
    return args.func(args)
