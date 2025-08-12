## SafeSpeak Backend (FastAPI)

Real-time audio-based threat detection backend for Android/React Native clients. Receives short audio chunks (2–3s), performs speech-to-text (Whisper with Vosk fallback), NLP threat intent classification (DistilBERT zero-shot + keywords), frequency-based anomaly detection (librosa), and logs alerts to Firestore with optional FCM push notifications.

### Features
- /stream-audio endpoint for PCM/WAV chunks (multipart/form-data)
- Whisper (medium.en) STT with Vosk fallback
- Zero-shot DistilBERT classification + keyword spotting
- Librosa-based heuristic detection for screams, glass breaks, gunshots
- Firestore logging and FCM topic notifications
- Cloud Run friendly, free-tier compatible

### Requirements
- Python 3.11
- Firebase project (service account JSON)
- Optional: GCS bucket for storing audio snippets

### Setup
1. Clone repo and create virtualenv
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Create `.env` from `.env.example` and fill values
   - `FIREBASE_CREDENTIALS_JSON`: path to service account JSON or raw JSON string
   - `UPLOAD_AUDIO_TO_GCS` + `GCS_BUCKET_NAME` if you want uploaded audio URLs
   - `VOSK_MODEL_PATH` if you want offline fallback (download model and mount path)
3. Run locally
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
   ```

### Android Integration
- POST `multipart/form-data` to `/stream-audio`
  - field `audio`: 2–3s chunk, either WAV or raw PCM16LE
  - optional fields: `sample_rate` (e.g., 16000), `channels` (1)
  - Authorization: `Bearer {Firebase_ID_Token}`
- Response: JSON with detection flags, scores, transcript, optional audio URL

### Firebase
- Alerts saved to `users/{uid}/alerts/{alertId}` with scores and transcript
- FCM sent to topic `alerts_{uid}` (subscribe device tokens on login)

### Deployment: Cloud Run (Free Tier)
1. Build image
   ```bash
   gcloud builds submit --tag gcr.io/$GCP_PROJECT/safespeak-backend
   ```
2. Deploy
   ```bash
   # If Dockerfile at repo root is available:
   gcloud run deploy safespeak-backend \
     --image gcr.io/$GCP_PROJECT/safespeak-backend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars PORT=8080 \
     --set-env-vars GCP_PROJECT_ID=$GCP_PROJECT \
     --set-env-vars FIREBASE_CREDENTIALS_JSON="$(cat service-account.json | tr -d '\n')" \
     --set-env-vars UPLOAD_AUDIO_TO_GCS=false \
     --set-env-vars GCS_BUCKET_NAME=

   # Or build using the alternate Dockerfile if needed:
   gcloud builds submit --tag gcr.io/$GCP_PROJECT/safespeak-backend -f cloudrun.Dockerfile
   gcloud run deploy safespeak-backend \
     --image gcr.io/$GCP_PROJECT/safespeak-backend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars PORT=8080 \
     --set-env-vars GCP_PROJECT_ID=$GCP_PROJECT \
     --set-env-vars FIREBASE_CREDENTIALS_JSON="$(cat service-account.json | tr -d '\n')" \
     --set-env-vars UPLOAD_AUDIO_TO_GCS=false \
     --set-env-vars GCS_BUCKET_NAME=
   ```
3. If using GCS upload, grant the Cloud Run service account Storage Object Admin on your bucket.

### Notes
- Whisper model loads at startup; consider smaller models if cold start is a concern (e.g., `base.en`).
- Vosk fallback used only if `VOSK_MODEL_PATH` is valid.
- Librosa thresholds are conservative; adjust in `app/audio/frequency.py`.
- For production, restrict CORS, validate content types, and set tighter size/timeouts.

### Project Structure
```
app/
  main.py
  config.py
  auth.py
  schemas.py
  audio/
    stt.py
    utils.py
    frequency.py
  models/
    nlp.py
  routers/
    stream.py
  services/
    firebase.py
```

### License
MIT 