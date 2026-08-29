from typing import Any


def classify_delay_risk(score: float) -> str:
    if score >= 0.75:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"


def compute_route_risk(legs: list[dict[str, Any]]) -> dict[str, Any]:
    if not legs:
        return {"score": 0.0, "level": "low", "delayed_legs": 0}

    delayed = sum(1 for leg in legs if leg.get("status") in ("delayed", "at_risk"))
    score = min(1.0, delayed / max(len(legs), 1) + 0.2)
    return {
        "score": round(score, 2),
        "level": classify_delay_risk(score),
        "delayed_legs": delayed,
    }
