"""Shared data structure for one piece of observed evidence."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Indicator:
    id: str
    category: str
    description: str
    weight: float          # contribution to the rule score, 0..1
    evidence: str          # short snippet / value actually observed in the input
    strong: bool = False   # strong = meaningful on its own (not just urgency, a link, etc.)
    kind: str = "observed"  # observed = literally present in the input

    def to_dict(self) -> dict:
        return asdict(self)


def noisy_or(weights: list[float]) -> float:
    """Combine independent weak signals: 1 - prod(1 - w). Always in [0, 1)."""
    p = 1.0
    for w in weights:
        p *= 1.0 - max(0.0, min(w, 0.99))
    return round(1.0 - p, 4)
