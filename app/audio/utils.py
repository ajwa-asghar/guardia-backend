import io
from typing import Tuple
import numpy as np
import soundfile as sf
import librosa

from ..config import settings


def is_wav(audio_bytes: bytes) -> bool:
    return len(audio_bytes) > 12 and audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE"


def to_mono(signal: np.ndarray) -> np.ndarray:
    if signal.ndim == 1:
        return signal
    return np.mean(signal, axis=1)


def ensure_wav_mono_16k(audio_bytes: bytes, assumed_sample_rate: int | None = None, assumed_channels: int | None = None) -> Tuple[bytes, int]:
    """Normalize bytes to 16kHz mono 16-bit PCM WAV.

    If input is WAV: decode -> resample -> re-encode.
    If input is raw PCM16LE: decode using assumed params -> resample -> encode.
    """
    target_sr = settings.default_sample_rate

    # Decode input into float32 signal in range [-1, 1]
    if is_wav(audio_bytes):
        data, sr = sf.read(io.BytesIO(audio_bytes), always_2d=False)
        if data.dtype != np.float32:
            data = data.astype(np.float32, copy=False)
    else:
        # raw PCM16LE
        if assumed_sample_rate is None:
            assumed_sample_rate = settings.default_sample_rate
        if assumed_channels is None:
            assumed_channels = settings.default_channels
        pcm = np.frombuffer(audio_bytes, dtype=np.int16)
        if assumed_channels > 1:
            # If stereo interleaved, average channels
            pcm = pcm.reshape(-1, assumed_channels).mean(axis=1)
        data = (pcm / 32768.0).astype(np.float32)
        sr = int(assumed_sample_rate)

    # Mono
    data = to_mono(data)

    # Resample to 16k if needed
    if sr != target_sr:
        data = librosa.resample(y=data, orig_sr=sr, target_sr=target_sr)
        sr = target_sr

    # Write WAV 16-bit PCM
    buf = io.BytesIO()
    sf.write(buf, data, sr, subtype="PCM_16", format="WAV")
    return buf.getvalue(), sr 