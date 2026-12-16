"""Run the same fictional planning loop locally or with a remote scoring map."""

import argparse
import json
import secrets
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from .agent import shortlist
from .overlap import blind, discover, reveal_hooks
from .scoring import Evaluation, Signals, assess, score_candidate, select_plan

ScoreJob = tuple[str, Signals, Signals]
Dispatch = Callable[[list[ScoreJob]], list[Evaluation]]
FIXTURE = Path(__file__).resolve().parents[1] / "demo_data" / "london_demo.json"


def _approvals(names: list[str], action: str, interactive: bool) -> tuple[bool, bool]:
    a, b = (
        input(f"{name}: approve {action}? [y/N] ").strip().lower() in {"y", "yes"}
        if interactive else True
        for name in names
    )
    print(f"[consent] {action}: {names[0]}={'yes' if a else 'no'}, {names[1]}={'yes' if b else 'no'}")
    return a, b


def run_demo(dispatch: Dispatch, *, backend: str, interactive: bool = False) -> None:
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    a, b = fixture["participants"]
    names = [a["name"], b["name"]]
    print(f"Soulprint | FICTIONAL DEMO DATA | {names[0]} + {names[1]} | {backend}")
    if not interactive:
        print("[consent] scripted demo responses; use --interactive to decide")

    key = secrets.token_bytes(32)
    left, right = (blind(person["approved_ids"], key) for person in (a, b))
    count = discover(left, right, consent=_approvals(names, "compare approved items", interactive))
    if count is None:
        print("[overlap] comparison declined")
        return
    print(f"[overlap] {count} shared approved {'item' if count == 1 else 'items'}; no item IDs disclosed")
    if not count:
        return
    hooks = reveal_hooks(
        left, right,
        allowed_hooks=fixture["allowed_hooks"], session_key=key,
        consent=_approvals(names, "reveal approved hooks", interactive),
    )
    if not hooks:
        print("[overlap] no hook released; planning stopped")
        return
    print(f"[overlap] released hook: {', '.join(hooks)}")

    catalog = fixture["catalog"]
    disruption = fixture["disruption"]
    excluded: set[str] = set()
    for attempt in range(2):
        candidates, decision = shortlist(hooks, catalog, excluded)
        print(f"[agent] {decision}: {', '.join(entry['id'] for entry in candidates) or 'none'}")
        if not candidates:
            break
        jobs = [(entry["id"], assess(entry, a["profile"]), assess(entry, b["profile"])) for entry in candidates]
        print(f"[{backend}] dispatch {len(jobs)} score_candidate job(s), one per candidate")
        results = dispatch(jobs)
        for result in results:
            ua, ub = result["utility_a"], result["utility_b"]
            print(
                f"[{backend}] {result['candidate_id']}: feasible={result['feasible']}, "
                f"U_A={ua}, U_B={ub}, product={ua * ub}"
            )
        best = select_plan(results)
        if best is None:
            print("[agent] no mutually feasible plan")
            break
        candidate = next(entry for entry in candidates if entry["id"] == best["candidate_id"])
        start = datetime.fromisoformat(candidate["start"]).strftime("%A %H:%M")
        end = datetime.fromisoformat(candidate["end"]).strftime("%H:%M")
        print(
            f"[agent] Nash winner: {candidate['title']} | {candidate['city']}, "
            f"{start}–{end} | £{candidate['price_gbp']} each"
        )
        if not all(_approvals(names, f"plan {candidate['id']}", interactive)):
            print("[plan] declined; no plan accepted")
            break
        print(f"[plan] accepted in this demo: {candidate['id']} (no reservation created)")
        if attempt != 0 or candidate["id"] != disruption["moved_candidate_id"]:
            break
        excluded.add(candidate["id"])
        catalog = disruption["replacement_catalog"]
        print(f"[disruption] simulated host moved {candidate['id']}; replanning requires fresh approval")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", required=True, help="score without Modal")
    parser.add_argument("--interactive", action="store_true", help="prompt for both participants' decisions")
    args = parser.parse_args()
    run_demo(
        lambda jobs: [score_candidate(*job) for job in jobs],
        backend="local", interactive=args.interactive,
    )


if __name__ == "__main__":
    main()
