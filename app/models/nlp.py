from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Tuple

import numpy as np
from transformers import pipeline

from ..config import settings


INTENT_LABELS = [
    "violent threat",
    "emergency",
    "domestic abuse",
    "gun violence",
    "assault",
    "help request",
    "robbery",
]

KEYWORDS = {
    "help": 0.9,
    "call 911": 1.0,
    "call the police": 0.95,
    "gun": 0.9,
    "shots": 0.8,
    "shoot": 0.9,
    "knife": 0.8,
    "he's hurting me": 1.0,
    "stop": 0.6,
    "don't touch me": 1.0,
    "rape": 1.0,
    "kill": 0.9,
}


@dataclass
class NLPResult:
    text: str
    threat_score: float
    matched_keywords: List[str]


class NLPDetector:
    def __init__(self) -> None:
        self._clf = None

    def warmup(self) -> None:
        try:
            # zero-shot with DistilBERT MNLI
            self._clf = pipeline("zero-shot-classification", model=settings.nlp_model_name_or_path)
        except Exception:
            self._clf = None

    def _keyword_score(self, text: str) -> Tuple[float, List[str]]:
        text_low = text.lower()
        matched: List[str] = []
        score = 0.0
        for kw, kw_score in KEYWORDS.items():
            if kw in text_low:
                matched.append(kw)
                score = max(score, kw_score)
        return score, matched

    def analyze(self, text: str) -> NLPResult:
        if not text:
            return NLPResult(text="", threat_score=0.0, matched_keywords=[])

        kw_score, kws = self._keyword_score(text)

        zsl_score = 0.0
        if self._clf is not None:
            try:
                out = self._clf(text, INTENT_LABELS, multi_label=True)
                # Aggregate top class probabilities
                scores = out.get("scores", [])
                zsl_score = float(np.clip(max(scores) if scores else 0.0, 0.0, 1.0))
            except Exception:
                zsl_score = 0.0

        # Combine with a slight preference to keyword match
        combined = float(np.clip(0.6 * zsl_score + 0.4 * kw_score, 0.0, 1.0))
        return NLPResult(text=text, threat_score=combined, matched_keywords=kws)


_detector_singleton: NLPDetector | None = None


def nlp_detector() -> NLPDetector:
    global _detector_singleton
    if _detector_singleton is None:
        _detector_singleton = NLPDetector()
    return _detector_singleton 