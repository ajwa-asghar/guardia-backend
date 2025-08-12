from __future__ import annotations
import io
from dataclasses import dataclass
import numpy as np
import librosa
import soundfile as sf

from ..config import settings


@dataclass
class FrequencyScores:
    scream: float
    glass: float
    gunshot: float


class FrequencyAnalyzer:
    def __init__(self) -> None:
        pass

    def warmup(self) -> None:
        return None

    def _load(self, wav_bytes: bytes) -> tuple[np.ndarray, int]:
        y, sr = sf.read(io.BytesIO(wav_bytes), dtype="float32")
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        if sr != settings.default_sample_rate:
            y = librosa.resample(y=y, orig_sr=sr, target_sr=settings.default_sample_rate)
            sr = settings.default_sample_rate
        return y, sr

    def _energy(self, y: np.ndarray) -> float:
        rms = librosa.feature.rms(y=y).mean()
        # Map typical rms ~ [0, 0.2] into [0,1]
        return float(np.clip(rms / 0.2, 0.0, 1.0))

    def _high_freq_ratio(self, y: np.ndarray, sr: int, split_hz: int = 3000) -> float:
        S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256))
        freqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
        high = S[freqs >= split_hz].mean()
        low = S[freqs < split_hz].mean() + 1e-6
        ratio = high / low
        return float(np.clip((ratio - 0.5) / 2.0, 0.0, 1.0))

    def _spectral_flux(self, y: np.ndarray) -> float:
        S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256))
        flux = np.diff(S, axis=1)
        flux = np.maximum(flux, 0.0).mean()
        return float(np.clip(flux / 1.0, 0.0, 1.0))

    def _centroid(self, y: np.ndarray, sr: int) -> float:
        c = librosa.feature.spectral_centroid(y=y, sr=sr).mean()
        # Normalize by Nyquist
        return float(np.clip(c / (sr / 2.0), 0.0, 1.0))

    def score(self, wav_bytes: bytes) -> FrequencyScores:
        y, sr = self._load(wav_bytes)
        energy = self._energy(y)
        high_ratio = self._high_freq_ratio(y, sr)
        flux = self._spectral_flux(y)
        centroid = self._centroid(y, sr)
        zcr = librosa.feature.zero_crossing_rate(y).mean()
        zcr_norm = float(np.clip((zcr - 0.05) / 0.2, 0.0, 1.0))

        # Heuristics (simple, conservative)
        scream_score = float(np.clip(0.4 * energy + 0.3 * centroid + 0.3 * zcr_norm, 0.0, 1.0))
        glass_score = float(np.clip(0.5 * high_ratio + 0.3 * flux + 0.2 * energy, 0.0, 1.0))
        gunshot_score = float(np.clip(0.4 * energy + 0.4 * flux + 0.2 * high_ratio, 0.0, 1.0))

        return FrequencyScores(scream=scream_score, glass=glass_score, gunshot=gunshot_score)


_singleton_freq: FrequencyAnalyzer | None = None


def frequency_analyzer() -> FrequencyAnalyzer:
    global _singleton_freq
    if _singleton_freq is None:
        _singleton_freq = FrequencyAnalyzer()
    return _singleton_freq 