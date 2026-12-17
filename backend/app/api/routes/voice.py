from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.validation import validate_media_magic_bytes
from app.database.base import get_db
from app.models.entities import ApiUsage, User
from app.services.speech.transcriber import transcribe_media_file
from app.services.speech.tts_service import synthesize_female_speech

router = APIRouter(prefix="/voice", tags=["Voice & Female TTS"])


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")
    rate: float = Field(default=1.0, ge=0.5, le=2.0)


@router.get("/voices")
def list_voice_catalog(current_user: User = Depends(get_current_user)):
    settings = get_settings()
    return {
        "tts_provider": settings.TTS_PROVIDER,
        "google_cloud_configured": bool(settings.GOOGLE_TTS_API_KEY),
        "female_voices": [
            {
                "language": "en-IN",
                "edge_tts": settings.EDGE_TTS_VOICE_EN,
                "google_cloud": settings.GOOGLE_TTS_VOICE_EN,
                "gender": "FEMALE",
            },
            {
                "language": "ta-IN",
                "edge_tts": settings.EDGE_TTS_VOICE_TA,
                "google_cloud": settings.GOOGLE_TTS_VOICE_TA,
                "gender": "FEMALE",
            },
        ],
    }


@router.post("/speak")
async def voice_speak(
    payload: SpeakRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Check monthly TTS budget before calling external TTS
    user_settings = current_user.settings
    char_limit = user_settings.monthly_tts_char_limit if user_settings else 200000
    used_chars = sum(
        u.output_tokens
        for u in db.query(ApiUsage).filter(ApiUsage.user_id == current_user.id, ApiUsage.provider.like("%tts%")).all()
    )
    if used_chars >= char_limit:
        return {
            "mode": "client_tts",
            "reason": "Monthly TTS character budget reached; using on-device female voice fallback.",
            "text": payload.text,
            "language": payload.language,
        }

    res = await synthesize_female_speech(
        payload.text,
        language=payload.language,
        rate=payload.rate,
    )
    db.add(
        ApiUsage(
            user_id=current_user.id,
            provider=res.provider,
            model=res.voice_id,
            input_tokens=res.char_count,
            output_tokens=res.char_count,
            estimated_cost_usd=res.estimated_cost_usd,
        )
    )
    db.commit()

    if res.audio_bytes:
        return Response(
            content=res.audio_bytes,
            media_type=res.mime_type,
            headers={
                "X-Zeno-TTS-Provider": res.provider,
                "X-Zeno-TTS-Voice": res.voice_id,
            },
        )
    return {
        "mode": "client_tts",
        "provider": res.provider,
        "voice_id": res.voice_id,
        "text": payload.text,
        "language": payload.language,
    }


@router.post("/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    language: str = Form("en"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ext = Path(file.filename or "voice.webm").suffix.lower() or ".webm"
    raw = await file.read()
    if len(raw) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio exceeds upload limit")
    if not validate_media_magic_bytes(ext, raw):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media signature")

    tmp_dir = settings.storage_path / "recordings" / current_user.id
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"tmp_{uuid.uuid4().hex}{ext}"
    tmp_path.write_bytes(raw)
    try:
        tr = await transcribe_media_file(tmp_path, language_mode=language)
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="voice.transcribe",
            target_type="voice",
            details={"provider": tr.provider, "language": tr.language_detected},
        )
        db.commit()
        return {
            "text": tr.full_text,
            "language_detected": tr.language_detected,
            "provider": tr.provider,
            "duration_seconds": tr.duration_seconds,
        }
    finally:
        tmp_path.unlink(missing_ok=True)
