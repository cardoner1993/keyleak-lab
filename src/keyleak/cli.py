import argparse
import importlib.util

from .run import run_scenario, scripted_agent
from .scenarios import SCENARIOS

COLUMNS = (("No fix", "baseline"), ("keybroker", "keybroker"))
W = 40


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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="keyleak")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run every scenario offline with a scripted agent").set_defaults(func=cmd_demo)
    args = parser.parse_args(argv)
    return args.func(args)
