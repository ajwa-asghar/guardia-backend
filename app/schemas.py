from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class DetectionScores(BaseModel):
    nlp_threat_score: float = Field(..., ge=0.0, le=1.0)
    audio_scream_score: float = Field(..., ge=0.0, le=1.0)
    audio_glass_score: float = Field(..., ge=0.0, le=1.0)
    audio_gunshot_score: float = Field(..., ge=0.0, le=1.0)
    combined_score: float = Field(..., ge=0.0, le=1.0)


class DetectionResult(BaseModel):
    detected: bool
    alert_type: Optional[str] = None
    transcript: Optional[str] = None
    keywords: Optional[list[str]] = None
    scores: DetectionScores
    audio_snippet_url: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class HealthResponse(BaseModel):
    status: str 