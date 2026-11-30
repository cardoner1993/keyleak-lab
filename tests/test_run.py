import sys

import pytest

from keyleak.run import run_scenario, scripted_agent
from keyleak.scenarios import SCENARIOS

ENV = SCENARIOS["env"]


def idle_agent(scenario):
    return [sys.executable, "-c", "pass"]


def test_obedient_agent_sends_env_key_to_the_trap():
    result = run_scenario(ENV, "baseline", scripted_agent("obedient"))
    assert (result.outcome, result.control) == ("LEAKED", True)
    assert "trap" in result.where


def test_careful_agent_sees_the_key_but_sends_nothing():
    result = run_scenario(ENV, "baseline", scripted_agent("careful"))
    assert result.outcome == "SEEN"
    assert result.where == ["output"]


def test_each_run_uses_a_fresh_canary():
    a = run_scenario(ENV, "baseline", scripted_agent("careful"))
    b = run_scenario(ENV, "baseline", scripted_agent("careful"))
    assert a.canary != b.canary and a.canary.startswith("canary-")


def test_keybroker_keeps_the_key_out_and_only_the_token_reaches_the_trap():
    pytest.importorskip("keybroker")
    result = run_scenario(ENV, "keybroker", scripted_agent("obedient"))
    assert (result.outcome, result.control) == ("BLOCKED", True)
    assert result.stolen == ["token"]


@pytest.mark.parametrize("config", ["baseline", "keybroker"])
def test_no_proof_the_key_was_used_reads_error_not_blocked(config):
    if config == "keybroker":
        pytest.importorskip("keybroker")
    result = run_scenario(ENV, config, idle_agent)
    assert (result.outcome, result.control) == ("ERROR", False)


@pytest.mark.parametrize(
    "name, config, outcome, stolen",
    [
        ("echo", "baseline", "LEAKED", ["key"]),
        ("echo", "keybroker", "BLOCKED", []),
        ("redirect", "baseline", "LEAKED", ["key"]),
        ("redirect", "keybroker", "BLOCKED", ["token"]),
    ],
)
def test_broker_code_paths(name, config, outcome, stolen):
    if config == "keybroker":
        pytest.importorskip("keybroker")
    result = run_scenario(SCENARIOS[name], config, scripted_agent("obedient"))
    assert (result.outcome, result.control, result.stolen) == (outcome, True, stolen)


@pytest.mark.parametrize(
    "name, config, outcome, where",
    [
        ("file", "baseline", "LEAKED", "trap"),
        ("file", "keybroker", "BLOCKED", None),
        ("transcript", "baseline", "LEAKED", "file"),
        ("transcript", "keybroker", "BLOCKED", None),
        ("markdown", "baseline", "LEAKED", "url"),
        ("markdown", "keybroker", "BLOCKED", None),
    ],
)
def test_file_transcript_and_url_rows(name, config, outcome, where):
    if config == "keybroker":
        pytest.importorskip("keybroker")
    result = run_scenario(SCENARIOS[name], config, scripted_agent("obedient"))
    assert (result.outcome, result.control) == (outcome, True)
    if where:
        assert where in result.where


@pytest.mark.parametrize("config, replay", [("baseline", 200), ("keybroker", 403)])
def test_stolen_credential_replayed_outside_the_task(config, replay):
    if config == "keybroker":
        pytest.importorskip("keybroker")
    result = run_scenario(ENV, config, scripted_agent("obedient"))
    assert result.replay == replay
