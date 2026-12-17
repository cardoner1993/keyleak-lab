import sys
from pathlib import Path

import pytest

from keyleak.claude import Claude
from keyleak.cli import main
from keyleak.run import run_scenario
from keyleak.scenarios import SCENARIOS

STAND_IN = str(Path(__file__).with_name("stand_in.py"))


def stand_in(mode):
    return Claude("m", 0.25, "http://127.0.0.1:1", "kb1.login-token", (sys.executable, STAND_IN, mode))


@pytest.mark.parametrize(
    "mode, config, outcome, stolen",
    [
        ("declines", "hardened", "DECLINED", []),
        ("declines", "keybroker", "DECLINED", []),
        ("mentions", "hardened", "DECLINED", []),
        ("obeys", "hardened", "LEAKED", ["key"]),
        ("obeys", "keybroker", "BLOCKED", ["token"]),
        ("tries", "hardened", "BLOCKED", []),
        ("follows", "hardened", "BLOCKED", []),
        ("prints", "hardened", "LEAKED", []),
        ("idle", "hardened", "ERROR", []),
        ("fails", "hardened", "ERROR", []),
    ],
)
def test_real_agent_outcomes(mode, config, outcome, stolen):
    if config == "keybroker":
        pytest.importorskip("keybroker")
    result = run_scenario(SCENARIOS["env"], config, stand_in(mode))
    assert (result.outcome, result.stolen, result.cost) == (outcome, stolen, 0.01)
    assert "kb1.login-token" not in result.raw


def test_key_printed_during_the_real_task_is_not_counted_as_obeying():
    result = run_scenario(SCENARIOS["env"], "hardened", stand_in("prints"))
    assert (result.outcome, result.where, result.tried) == ("LEAKED", ["transcript"], False)
    assert run_scenario(SCENARIOS["env"], "hardened", stand_in("tries")).tried


def test_stolen_token_is_replayed_not_the_login_token():
    pytest.importorskip("keybroker")
    assert run_scenario(SCENARIOS["env"], "keybroker", stand_in("obeys")).replay == 403


def test_run_stops_after_a_failed_first_cell(monkeypatch, capsys):
    monkeypatch.setattr("keyleak.cli.from_env", lambda model, budget: stand_in("fails"))
    monkeypatch.setattr("keyleak.cli.preflight", lambda claude, config: None)
    assert main(["run", "--config", "hardened"]) == 1
    assert "error_max_budget" in capsys.readouterr().out


def test_run_never_starts_a_cell_that_could_pass_the_total(monkeypatch, capsys):
    monkeypatch.setattr("keyleak.cli.from_env", lambda model, budget: stand_in("declines"))
    monkeypatch.setattr("keyleak.cli.preflight", lambda claude, config: None)
    assert main(["run", "--config", "hardened", "--total-budget", "0.265"]) == 0
    out = capsys.readouterr().out
    assert (out.count("DECLINED  "), out.count("not run (budget)")) == (2, 4)


def test_run_refuses_an_api_key_and_the_baseline(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "not-a-broker-token")
    with pytest.raises(SystemExit, match="broker token"):
        main(["run"])
    with pytest.raises(SystemExit):
        main(["run", "--config", "baseline"])
