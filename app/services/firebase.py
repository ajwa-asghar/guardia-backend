from __future__ import annotations
import json
import os
import uuid
from typing import Any, Dict, Optional

import firebase_admin
from firebase_admin import credentials, firestore, messaging, storage

from ..config import settings


def _get_credentials():
    cred_json = settings.firebase_credentials_json
    if not cred_json:
        return None
    if os.path.isfile(cred_json):
        return credentials.Certificate(cred_json)
    # treat as raw JSON
    try:
        return credentials.Certificate(json.loads(cred_json))
    except Exception:
        return None


def init_firebase() -> None:
    if firebase_admin._apps:
        return
    cred = _get_credentials()
    opts: Dict[str, Any] = {}
    if settings.gcp_project_id:
        opts["projectId"] = settings.gcp_project_id
    if settings.gcs_bucket_name:
        opts["storageBucket"] = settings.gcs_bucket_name
    firebase_admin.initialize_app(credential=cred, options=opts or None)


def get_firestore():
    return firestore.client()


def save_alert(user_id: str, alert: Dict[str, Any]) -> str:
    db = get_firestore()
    alert_id = alert.get("alertId") or str(uuid.uuid4())
    alert["alertId"] = alert_id
    (
        db.collection("users")
        .document(user_id)
        .collection("alerts")
        .document(alert_id)
        .set(alert)
    )
    return alert_id


def upload_snippet(audio_bytes: bytes, content_type: str, user_id: str, alert_id: str) -> Optional[str]:
    if not settings.upload_audio_to_gcs or not settings.gcs_bucket_name:
        return None
    bucket = storage.bucket()
    blob = bucket.blob(f"alerts/{user_id}/{alert_id}.wav")
    blob.upload_from_string(audio_bytes, content_type=content_type)
    try:
        blob.make_public()
        return blob.public_url
    except Exception:
        # return gs:// path as fallback
        return f"gs://{settings.gcs_bucket_name}/{blob.name}"


def send_fcm_to_topic(topic: str, title: str, body: str, data: Dict[str, str]) -> None:
    msg = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data,
        topic=topic,
    )
    messaging.send(msg) 