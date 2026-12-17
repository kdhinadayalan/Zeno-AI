import base64
from dataclasses import dataclass
from typing import Optional

import httpx

from app.core.config import get_settings


@dataclass
class TTSResult:
    audio_bytes: Optional[bytes]
    mime_type: str
    provider: str
    voice_id: str
    char_count: int
    estimated_cost_usd: float


def _has_tamil(text: str) -> bool:
    return any("\u0b80" <= ch <= "\u0bff" for ch in text)


def select_female_voice(language: str, text: str, provider_kind: str) -> tuple[str, str]:
    is_tamil = language.startswith("ta") or (language in ("ta-en", "auto") and _has_tamil(text))
    settings = get_settings()
    if provider_kind == "google_cloud":
        return (
            settings.GOOGLE_TTS_VOICE_TA if is_tamil else settings.GOOGLE_TTS_VOICE_EN,
            "ta-IN" if is_tamil else "en-IN",
        )
    return (
        settings.EDGE_TTS_VOICE_TA if is_tamil else settings.EDGE_TTS_VOICE_EN,
        "ta-IN" if is_tamil else "en-IN",
    )


async def synthesize_female_speech(
    text: str,
    *,
    language: str = "en",
    rate: float = 1.0,
) -> TTSResult:
    """Provider-independent Female TTS layer:
    1. Google Cloud TTS (e.g., Chirp 3 HD Aoede) if GOOGLE_TTS_API_KEY is configured.
    2. Free Edge-TTS neural female voices (en-IN-NeerjaNeural / ta-IN-PallaviNeural).
    3. Graceful client_tts fallback if network is unavailable.
    """
    settings = get_settings()
    clean_text = text.strip()[:2500]
    char_count = len(clean_text)
    mode = settings.TTS_PROVIDER.lower().strip()

    if mode == "client_only" or not clean_text:
        return TTSResult(None, "application/json", "client_tts", "device-female", char_count, 0.0)

    # 1. Google Cloud Text-to-Speech (Chirp 3 HD Aoede) when configured
    if settings.GOOGLE_TTS_API_KEY and mode in ("auto", "google_cloud"):
        voice_name, lang_code = select_female_voice(language, clean_text, "google_cloud")
        try:
            payload = {
                "input": {"text": clean_text},
                "voice": {
                    "languageCode": lang_code,
                    "name": voice_name,
                    "ssmlGender": "FEMALE",
                },
                "audioConfig": {
                    "audioEncoding": "MP3",
                    "speakingRate": max(0.5, min(2.0, rate)),
                },
            }
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://texttospeech.googleapis.com/v1/text:synthesize",
                    params={"key": settings.GOOGLE_TTS_API_KEY},
                    json=payload,
                )
                resp.raise_for_status()
                audio_b64 = resp.json().get("audioContent")
                if audio_b64:
                    # Chirp 3 HD is $30 per 1M chars after free 1M/mo allowance
                    est_cost = round((char_count / 1_000_000) * 30.0, 6)
                    return TTSResult(
                        audio_bytes=base64.b64decode(audio_b64),
                        mime_type="audio/mpeg",
                        provider="google_cloud_tts",
                        voice_id=voice_name,
                        char_count=char_count,
                        estimated_cost_usd=est_cost,
                    )
        except Exception:
            if mode == "google_cloud":
                return TTSResult(None, "application/json", "client_tts", voice_name, char_count, 0.0)

    # 2. Free Edge-TTS neural female voice (zero API key required)
    if mode in ("auto", "edge_tts"):
        voice_name, _ = select_female_voice(language, clean_text, "edge_tts")
        try:
            import edge_tts  # type: ignore

            pct = int(round((max(0.5, min(1.8, rate)) - 1.0) * 100))
            rate_str = f"{pct:+d}%"
            comm = edge_tts.Communicate(clean_text, voice_name, rate=rate_str)
            chunks = bytearray()
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    chunks.extend(chunk["data"])
            if len(chunks) > 0:
                return TTSResult(
                    audio_bytes=bytes(chunks),
                    mime_type="audio/mpeg",
                    provider="edge_tts_free",
                    voice_id=voice_name,
                    char_count=char_count,
                    estimated_cost_usd=0.0,
                )
        except Exception:
            pass

    return TTSResult(None, "application/json", "client_tts", "device-female", char_count, 0.0)
