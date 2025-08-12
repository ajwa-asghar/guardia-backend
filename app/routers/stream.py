from __future__ import annotations
import time
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from ..auth import get_current_user
from ..config import settings
from ..schemas import DetectionResult, DetectionScores
from ..audio.utils import ensure_wav_mono_16k
from ..audio.stt import stt_engine
from ..audio.frequency import frequency_analyzer
from ..models.nlp import nlp_detector
from ..services.firebase import save_alert, send_fcm_to_topic, upload_snippet

router = APIRouter(prefix="", tags=["stream"])


@router.post("/stream-audio", response_model=DetectionResult)
async def stream_audio(
    audio: UploadFile = File(...),
    sample_rate: Optional[int] = Form(None),
    channels: Optional[int] = Form(None),
    user=Depends(get_current_user),
) -> DetectionResult:
    # Security & limits
    content = await audio.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio file")
    if len(content) > settings.max_audio_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio chunk too large")

    # Normalize to WAV 16k mono
    wav_bytes, sr = ensure_wav_mono_16k(content, sample_rate, channels)

    # STT
    stt = stt_engine()
    stt_out = stt.transcribe(wav_bytes, sr)

    # NLP threat score
    nlp = nlp_detector()
    nlp_out = nlp.analyze(stt_out.text)

    # Frequency analysis
    freq = frequency_analyzer()
    freq_scores = freq.score(wav_bytes)

    # Combine scores
    freq_max = max(freq_scores.scream, freq_scores.glass, freq_scores.gunshot)
    combined = 0.6 * nlp_out.threat_score + 0.4 * freq_max
    if nlp_out.matched_keywords:
        combined = min(1.0, combined + 0.1)

    detected = combined >= settings.min_confidence_to_alert
    alert_type = None
    if detected:
        # decide alert_type by strongest signal
        if freq_scores.gunshot > 0.8:
            alert_type = "gunshot"
        elif freq_scores.glass > 0.8:
            alert_type = "glass_break"
        elif freq_scores.scream > 0.7:
            alert_type = "scream"
        else:
            alert_type = "speech_threat"

    # Prepare response data
    scores = DetectionScores(
        nlp_threat_score=float(nlp_out.threat_score),
        audio_scream_score=float(freq_scores.scream),
        audio_glass_score=float(freq_scores.glass),
        audio_gunshot_score=float(freq_scores.gunshot),
        combined_score=float(combined),
    )

    audio_url = None
    alert_id = str(uuid.uuid4())

    if detected:
        # Save alert to Firestore
        ts_ms = int(time.time() * 1000)
        uid = user["uid"]
        audio_url = upload_snippet(wav_bytes, "audio/wav", uid, alert_id)
        alert_doc = {
            "alertId": alert_id,
            "timestamp": ts_ms,
            "type": alert_type,
            "transcript": stt_out.text,
            "keywords": nlp_out.matched_keywords,
            "scores": {
                "nlp": scores.nlp_threat_score,
                "scream": scores.audio_scream_score,
                "glass": scores.audio_glass_score,
                "gunshot": scores.audio_gunshot_score,
                "combined": scores.combined_score,
            },
            "audioUrl": audio_url,
        }
        save_alert(uid, alert_doc)

        # Send FCM to user-specific topic
        topic = f"{settings.fcm_default_topic_prefix}_{uid}"
        title = "Potential Threat Detected"
        body = f"{alert_type or 'threat'} (confidence {scores.combined_score:.2f})"
        data = {
            "alertId": alert_id,
            "type": alert_type or "unknown",
            "confidence": f"{scores.combined_score:.2f}",
        }
        try:
            send_fcm_to_topic(topic, title, body, data)
        except Exception:
            # Do not fail request if notification fails
            pass

    return DetectionResult(
        detected=detected,
        alert_type=alert_type,
        transcript=stt_out.text or None,
        keywords=nlp_out.matched_keywords or None,
        scores=scores,
        audio_snippet_url=audio_url,
        meta={"sample_rate": sr},
    ) 