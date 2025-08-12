import io
import os
import tempfile
from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np

from ..config import settings

# Whisper
try:
    import whisper  # type: ignore
except Exception:  # pragma: no cover
    whisper = None

# Vosk fallback
try:
    from vosk import Model as VoskModel, KaldiRecognizer  # type: ignore
except Exception:  # pragma: no cover
    VoskModel = None
    KaldiRecognizer = None


@dataclass
class STTOutput:
    text: str
    confidence: float


class SpeechToTextEngine:
    def __init__(self) -> None:
        self._whisper_model = None
        self._vosk_model = None

    def warmup(self) -> None:
        # Preload models if possible
        if whisper is not None:
            try:
                self._whisper_model = whisper.load_model(settings.whisper_model_name)
            except Exception:
                self._whisper_model = None
        if settings.enable_vosk_fallback and VoskModel is not None and os.path.isdir(settings.vosk_model_path):
            try:
                self._vosk_model = VoskModel(settings.vosk_model_path)
            except Exception:
                self._vosk_model = None

    def _transcribe_with_whisper(self, wav_bytes: bytes, sample_rate: int) -> Optional[STTOutput]:
        if whisper is None:
            return None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
                tmp.write(wav_bytes)
                tmp.flush()
                model = self._whisper_model or whisper.load_model(settings.whisper_model_name)
                result = model.transcribe(tmp.name, language="en")
                text = result.get("text", "").strip()
                # Whisper does not return an overall confidence; approximate via avg probs
                segments = result.get("segments", [])
                if segments:
                    conf = float(np.mean([seg.get("avg_logprob", -5.0) for seg in segments]))
                    # map logprob ~[-5,0] to [0,1]
                    confidence = max(0.0, min(1.0, 1.0 + conf / 5.0))
                else:
                    confidence = 0.5 if text else 0.0
                return STTOutput(text=text, confidence=confidence)
        except Exception:
            return None

    def _transcribe_with_vosk(self, wav_bytes: bytes, sample_rate: int) -> Optional[STTOutput]:
        if self._vosk_model is None or KaldiRecognizer is None:
            return None
        try:
            rec = KaldiRecognizer(self._vosk_model, sample_rate)
            rec.SetWords(True)
            rec.AcceptWaveform(wav_bytes)
            res = rec.Result()
            import json

            data = json.loads(res)
            text = data.get("text", "").strip()
            # Vosk has no confidence; estimate from average word conf if available
            words = data.get("result", [])
            if words:
                confidence = float(np.mean([w.get("conf", 0.5) for w in words]))
            else:
                confidence = 0.5 if text else 0.0
            return STTOutput(text=text, confidence=confidence)
        except Exception:
            return None

    def transcribe(self, wav_bytes: bytes, sample_rate: int) -> STTOutput:
        # Try Whisper first
        out = self._transcribe_with_whisper(wav_bytes, sample_rate)
        if out is not None and out.text:
            return out
        # Fallback to Vosk
        if settings.enable_vosk_fallback:
            out = self._transcribe_with_vosk(wav_bytes, sample_rate)
            if out is not None:
                return out
        return STTOutput(text="", confidence=0.0)


_singleton_stt: Optional[SpeechToTextEngine] = None


def stt_engine() -> SpeechToTextEngine:
    global _singleton_stt
    if _singleton_stt is None:
        _singleton_stt = SpeechToTextEngine()
    return _singleton_stt 