"""Candidate-local preparation, worker scoring and Nash selection."""

from typing import TypedDict


class Candidate(TypedDict):
    id: str
    title: str
    city: str
    start: str
    end: str
    price_gbp: int
    venue_id: str
    tags: list[str]
    format: str


class Profile(TypedDict):
    budget_gbp: int
    free: list[list[str]]
    travel_minutes: dict[str, int]
    max_travel_minutes: int
    format_ratings: dict[str, int]


class Signals(TypedDict):
    within_budget: bool
    available: bool
    reachable: bool
    format_rating: int
    short_trip: bool


class Evaluation(TypedDict):
    candidate_id: str
    feasible: bool
    utility_a: int
    utility_b: int


def assess(candidate: Candidate, profile: Profile) -> Signals:
    travel = profile["travel_minutes"].get(candidate["venue_id"])
    return {
        "within_budget": candidate["price_gbp"] <= profile["budget_gbp"],
        "available": any(
            start <= candidate["start"] < candidate["end"] <= end
            for start, end in profile["free"]
        ),
        "reachable": travel is not None and travel <= profile["max_travel_minutes"],
        "format_rating": profile["format_ratings"].get(candidate["format"], 0),
        "short_trip": travel is not None and travel <= 25,
    }


def utility(signals: Signals) -> int:
    if not (signals["within_budget"] and signals["available"] and signals["reachable"]):
        return 0
    return 1 + signals["format_rating"] + int(signals["short_trip"])


def score_candidate(candidate_id: str, a: Signals, b: Signals) -> Evaluation:
    ua, ub = utility(a), utility(b)
    return {
        "candidate_id": candidate_id,
        "feasible": ua > 0 and ub > 0,
        "utility_a": ua,
        "utility_b": ub,
    }


def select_plan(results: list[Evaluation]) -> Evaluation | None:
    return min(
        (result for result in results if result["feasible"]),
        key=lambda result: (
            -(result["utility_a"] * result["utility_b"]),
            result["candidate_id"],
        ),
        default=None,
    )
