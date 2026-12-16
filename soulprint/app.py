"""Modal entry point for Soulprint's candidate-scoring fan-out."""

import modal

from soulprint.demo import ScoreJob, run_demo
from soulprint.scoring import Evaluation, Signals, score_candidate as evaluate

app = modal.App("soulprint")
image = modal.Image.debian_slim(python_version="3.11").add_local_python_source("soulprint")


@app.function(image=image)
def score_candidate(candidate_id: str, a: Signals, b: Signals) -> Evaluation:
    return evaluate(candidate_id, a, b)


@app.local_entrypoint()
def main(interactive: bool = False) -> None:
    def dispatch(jobs: list[ScoreJob]) -> list[Evaluation]:
        return list(score_candidate.starmap(jobs))

    run_demo(dispatch, backend="Modal", interactive=interactive)
