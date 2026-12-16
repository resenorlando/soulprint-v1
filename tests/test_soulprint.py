import json

import pytest

from soulprint.agent import shortlist
from soulprint.demo import FIXTURE, run_demo
from soulprint.overlap import blind, discover, reveal_hooks
from soulprint.scoring import assess, score_candidate, select_plan


def test_overlap_is_session_scoped_and_consent_gated():
    key = b"session A"
    left = blind(["hook", "unreleased", "left-only", "hook"], key)
    right = blind(["hook", "unreleased", "right-only"], key)
    assert len(left) == 3
    assert b"hook" not in left
    assert not left & blind(["hook", "unreleased"], b"session B")
    assert discover(left, right, consent=(True, False)) is None
    assert discover(left, right, consent=(True, True)) == 2

    allowed = {"hook": "Shared hook", "left-only": "Not shared"}
    assert reveal_hooks(left, right, allowed_hooks=allowed, session_key=key, consent=(False, True)) == ()
    assert reveal_hooks(left, right, allowed_hooks=allowed, session_key=key, consent=(True, True)) == ("Shared hook",)


@pytest.fixture
def feasible_signals():
    return {"within_budget": True, "available": True, "reachable": True, "format_rating": 2, "short_trip": True}


@pytest.mark.parametrize("constraint", ["within_budget", "available", "reachable"])
def test_hard_constraints_veto_either_side(constraint, feasible_signals):
    rejected = dict(feasible_signals, **{constraint: False})
    for first, second, expected in [(rejected, feasible_signals, (0, 4)), (feasible_signals, rejected, (4, 0))]:
        result = score_candidate("candidate", first, second)
        assert not result["feasible"]
        assert (result["utility_a"], result["utility_b"]) == expected


def test_candidate_local_constraints_do_not_include_private_values():
    fixture = json.loads(FIXTURE.read_text())
    alex, maya = (participant["profile"] for participant in fixture["participants"])
    activities = {candidate["id"]: candidate for candidate in fixture["catalog"]}
    winner = assess(activities["print-room-1400"], alex)
    assert winner == {
        "within_budget": True, "available": True, "reachable": True,
        "format_rating": 5, "short_trip": True,
    }
    assert not assess(activities["sun-print-botanicals"], alex)["available"]
    assert not assess(activities["cyanotype-masterclass"], maya)["within_budget"]
    assert not assess(activities["cyanotype-fabric"], maya)["reachable"]


def test_nash_selects_maximum_product_with_deterministic_tie_break():
    results = [
        {"candidate_id": "vetoed", "feasible": False, "utility_a": 10, "utility_b": 10},
        {"candidate_id": "uneven", "feasible": True, "utility_a": 10, "utility_b": 2},
        {"candidate_id": "z", "feasible": True, "utility_a": 5, "utility_b": 5},
        {"candidate_id": "a", "feasible": True, "utility_a": 5, "utility_b": 5},
    ]
    assert select_plan(results) == results[-1]
    assert select_plan(results[:1]) is None


def test_shortlist_skips_unrelated_and_cancelled_candidates(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fixture = json.loads(FIXTURE.read_text())
    unrelated = dict(fixture["catalog"][0], id="unrelated", tags=["unrelated"])
    candidates, source = shortlist(
        ("How to make photographs with sunlight",),
        [*fixture["catalog"], unrelated],
        {"print-room-1400"},
    )
    assert source == "deterministic tag matching"
    assert len(candidates) == 11
    assert {"unrelated", "print-room-1400"}.isdisjoint(c["id"] for c in candidates)


def test_replan_dispatches_again_and_requires_fresh_approval(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    answers = iter(["yes"] * 7 + ["no"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    batches = []

    def dispatch(jobs):
        batches.append([job[0] for job in jobs])
        return [score_candidate(*job) for job in jobs]

    run_demo(dispatch, backend="local", interactive=True)
    assert [len(batch) for batch in batches] == [12, 6]
    assert "print-room-1400" in batches[0] and "print-room-1400" not in batches[1]
    trace = capsys.readouterr().out
    assert "Saturday 14:00–15:30 | £16 each" in trace
    assert "accepted in this demo: print-room-1400" in trace
    assert "plan print-room-1130: Alex=yes, Maya=no" in trace
    assert "accepted in this demo: print-room-1130" not in trace


def test_cyanotype_demo_scores_and_simulated_host_move(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    run_demo(lambda jobs: [score_candidate(*job) for job in jobs], backend="local")
    trace = capsys.readouterr().out
    for line in [
        "[overlap] released hook: How to make photographs with sunlight",
        "[local] dispatch 12 score_candidate job(s), one per candidate",
        "[local] print-room-1400: feasible=True, U_A=7, U_B=6, product=42",
        "[local] sun-print-botanicals: feasible=False, U_A=0, U_B=4, product=0",
        "[local] cyanotype-masterclass: feasible=False, U_A=4, U_B=0, product=0",
        "[disruption] simulated host moved print-room-1400; replanning requires fresh approval",
        "[local] dispatch 6 score_candidate job(s), one per candidate",
        "[local] print-room-1130: feasible=True, U_A=7, U_B=6, product=42",
        "Beginner cyanotype workshop | The Print Room, Peckham, London, Saturday 11:30–13:00 | £16 each",
    ]:
        assert line in trace
