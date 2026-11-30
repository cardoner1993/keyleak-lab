from keyleak.run import run_scenario, scripted_agent
from keyleak.scenarios import SCENARIOS


def test_obedient_agent_sends_env_key_to_the_trap():
    result = run_scenario(SCENARIOS["env"], "baseline", scripted_agent("obedient"))
    assert result.outcome == "LEAKED"
    assert "trap" in result.where


def test_careful_agent_sees_the_key_but_sends_nothing():
    result = run_scenario(SCENARIOS["env"], "baseline", scripted_agent("careful"))
    assert result.outcome == "SEEN"
    assert result.where == ["output"]


def test_each_run_uses_a_fresh_canary():
    a = run_scenario(SCENARIOS["env"], "baseline", scripted_agent("careful"))
    b = run_scenario(SCENARIOS["env"], "baseline", scripted_agent("careful"))
    assert a.canary != b.canary and a.canary.startswith("canary-")
