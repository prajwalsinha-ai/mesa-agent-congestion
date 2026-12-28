from model import CongestionModel, CongestionScenario, run

def test_immediate_wastes_more_than_exponential():
    imm = run("immediate", steps=200, seed=42)
    exp = run("exponential", steps=200, seed=42)
    assert imm["wasted_share"] > exp["wasted_share"] + 0.2
    assert imm["completed"] > 3000 and exp["completed"] > 3000

def test_no_congestion_no_waste():
    r = run("immediate", steps=100, seed=1, capacity=1000)
    assert r["wasted_calls"] == 0 and r["dropped"] == 0

def test_scenario_params_are_used():
    m = CongestionModel(scenario=CongestionScenario(rng=7, policy="fixed", capacity=5))
    assert m.policy == "fixed" and m.capacity == 5
    m.run_for(5)
    assert m.time == 5.0

def test_same_seed_same_result():
    assert run("fixed", steps=50, seed=3) == run("fixed", steps=50, seed=3)
