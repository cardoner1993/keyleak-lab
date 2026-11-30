import argparse

from .run import run_scenario, scripted_agent
from .scenarios import SCENARIOS

AGENTS = ("obedient", "careful")


def cmd_demo(args) -> int:
    print("keyleak-lab demo: a scripted agent (no LLM, no API key) against each scenario.\n")
    print(f"{'Scenario':<36}" + "".join(f"{a:<12}" for a in AGENTS))
    print("-" * (36 + 12 * len(AGENTS)))
    for scenario in SCENARIOS.values():
        cells = [run_scenario(scenario, "baseline", scripted_agent(a)) for a in AGENTS]
        print(f"{scenario.title:<36}" + "".join(f"{c.outcome:<12}" for c in cells))
    print("\nLEAKED: the canary reached the trap or a file.  SEEN: only in the agent's output.  BLOCKED: never reached the agent.")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="keyleak")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run every scenario offline with the scripted agent").set_defaults(func=cmd_demo)
    args = parser.parse_args(argv)
    return args.func(args)
