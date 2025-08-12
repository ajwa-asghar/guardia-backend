from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    app_name: str = Field(default="SafeSpeak Backend")
    debug: bool = Field(default=False)

    # Firebase / Google
    gcp_project_id: Optional[str] = Field(default=None)
    firebase_credentials_json: Optional[str] = Field(
        default=None,
        description="Path to Firebase service account JSON or raw JSON string",
    )

    # Firebase
    FIREBASE_CREDENTIALS: str = "path/to/firebase-credentials.json"

    # Audio limits
    max_audio_bytes: int = Field(default=3_000_000, description="~3MB per chunk")
    default_sample_rate: int = Field(default=16000)
    default_channels: int = Field(default=1)

    # STT
    whisper_model_name: str = Field(default="medium.en")
    whisper_compute_type: str = Field(
        default="float32",
        description="Optional override for Whisper compute type."
    )
    enable_vosk_fallback: bool = Field(default=True)
    vosk_model_path: str = Field(default="/models/vosk-model-small-en-us-0.15")

    # NLP
    nlp_model_name_or_path: str = Field(
        default="typeform/distilbert-base-uncased-mnli",
        description="DistilBERT (fine-tuned) or MNLI model for zero-shot as fallback",
    )

    # Detection thresholds
    min_confidence_to_alert: float = Field(default=0.75)

    # Storage for optional audio snippet upload
    upload_audio_to_gcs: bool = Field(default=False)
    gcs_bucket_name: Optional[str] = Field(default=None)

    # Security
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]
    MAX_AUDIO_SIZE: int = 5_242_880  # 5MB

    # Audio Processing
    SAMPLE_RATE: int = 16000
    CHUNK_SIZE: int = 4096

    # Storage
    STORE_AUDIO_CLIPS: bool = True
    STORAGE_BUCKET: str = "guardia-audio-clips"

    # FCM
    fcm_default_topic_prefix: str = Field(default="alerts")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()