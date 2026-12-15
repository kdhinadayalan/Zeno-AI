from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import List, Optional
import wave

import httpx

from app.core.config import get_settings

VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi"}


def extract_audio_from_video_ffmpeg(video_path: Path) -> Optional[Path]:
    """Extracts a lightweight 16 kHz mono WAV audio track from video uploads using imageio-ffmpeg."""
    if video_path.suffix.lower() not in VIDEO_EXTS:
        return None
    out_wav = video_path.with_suffix(".extracted.wav")
    try:
        import imageio_ffmpeg  # type: ignore

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            str(out_wav),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=60)
        if proc.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 44:
            return out_wav
    except Exception:
        pass
    return None


@dataclass
class SegmentData:
    segment_index: int
    start_seconds: float
    end_seconds: float
    speaker_label: str
    text: str
    confidence: float
    is_uncertain: bool


@dataclass
class TranscriptionResult:
    full_text: str
    language_detected: str
    provider: str
    segments: List[SegmentData]
    duration_seconds: float


def probe_wav_duration(file_path: Path) -> float:
    try:
        if file_path.suffix.lower() == ".wav":
            with wave.open(str(file_path), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                if rate > 0:
                    return round(frames / float(rate), 2)
    except Exception:
        pass
    return 0.0


def build_segments_from_text(
    text: str,
    *,
    total_duration: float = 0.0,
    speaker_label: str = "Speaker 1",
) -> List[SegmentData]:
    raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(raw_lines) <= 1 and len(text) > 160:
        # Split into sentence-like chunks
        import re
        raw_lines = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", text.strip()) if s.strip()]

    if not raw_lines:
        return []

    est_total = total_duration if total_duration > 0 else max(10.0, len(text.split()) * 0.45)
    step = est_total / len(raw_lines)
    segments: List[SegmentData] = []
    for idx, line in enumerate(raw_lines):
        spk = speaker_label
        clean_line = line
        if ":" in line[:28]:
            prefix, rest = line.split(":", 1)
            if len(prefix.split()) <= 3 and rest.strip():
                spk = prefix.strip()
                clean_line = rest.strip()
        is_uncertain = "[unclear]" in clean_line.lower() or "[inaudible]" in clean_line.lower() or "??" in clean_line
        segments.append(
            SegmentData(
                segment_index=idx,
                start_seconds=round(idx * step, 2),
                end_seconds=round((idx + 1) * step, 2),
                speaker_label=spk,
                text=clean_line,
                confidence=0.6 if is_uncertain else 0.95,
                is_uncertain=is_uncertain,
            )
        )
    return segments


async def transcribe_media_file(
    file_path: Path,
    *,
    language_mode: str = "en",
    supplied_live_transcript: Optional[str] = None,
) -> TranscriptionResult:
    settings = get_settings()
    working_audio = extract_audio_from_video_ffmpeg(file_path) or file_path
    duration = probe_wav_duration(working_audio)

    # 1. If client supplied live SpeechRecognizer / Web Speech API transcript alongside audio
    if supplied_live_transcript and supplied_live_transcript.strip():
        segs = build_segments_from_text(supplied_live_transcript.strip(), total_duration=duration)
        return TranscriptionResult(
            full_text=supplied_live_transcript.strip(),
            language_detected=language_mode,
            provider="client_speech_api",
            segments=segs,
            duration_seconds=duration or (segs[-1].end_seconds if segs else 0.0),
        )

    # 2. If plain text transcript file uploaded for testing/import
    if file_path.suffix.lower() in (".txt", ".md", ".srt", ".vtt"):
        content = file_path.read_text(encoding="utf-8", errors="replace").strip()
        segs = build_segments_from_text(content, total_duration=duration)
        return TranscriptionResult(
            full_text=content,
            language_detected=language_mode,
            provider="text_import",
            segments=segs,
            duration_seconds=duration or (segs[-1].end_seconds if segs else 0.0),
        )

    # 3. Groq Whisper Free Tier (if GROQ_API_KEY configured)
    if settings.GROQ_API_KEY and settings.STT_PROVIDER in ("auto", "groq_whisper"):
        try:
            lang_hint = "ta" if language_mode == "ta" else ("en" if language_mode == "en" else None)
            data_fields = {
                "model": settings.GROQ_WHISPER_MODEL,
                "response_format": "verbose_json",
            }
            if lang_hint:
                data_fields["language"] = lang_hint

            async with httpx.AsyncClient(timeout=60.0) as client:
                with working_audio.open("rb") as f:
                    files = {"file": (working_audio.name, f, "application/octet-stream")}
                    resp = await client.post(
                        "https://api.groq.com/openai/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
                        data=data_fields,
                        files=files,
                    )
                    resp.raise_for_status()
                    res = resp.json()

            raw_segs = res.get("segments") or []
            segs: List[SegmentData] = []
            for idx, s in enumerate(raw_segs):
                txt = (s.get("text") or "").strip()
                avg_lp = float(s.get("avg_logprob", -0.2))
                uncertain = avg_lp < -0.9 or not txt
                segs.append(
                    SegmentData(
                        segment_index=idx,
                        start_seconds=float(s.get("start", 0.0)),
                        end_seconds=float(s.get("end", 0.0)),
                        speaker_label="Speaker 1",
                        text=txt or "[unclear audio]",
                        confidence=max(0.1, min(1.0, 1.0 + avg_lp)),
                        is_uncertain=uncertain,
                    )
                )
            full_text = (res.get("text") or "\n".join(s.text for s in segs)).strip()
            dur = float(res.get("duration", duration or (segs[-1].end_seconds if segs else 0.0)))
            if not segs and full_text:
                segs = build_segments_from_text(full_text, total_duration=dur)
            return TranscriptionResult(
                full_text=full_text,
                language_detected=res.get("language") or language_mode,
                provider="groq_whisper",
                segments=segs,
                duration_seconds=dur,
            )
        except Exception:
            pass

    # 3b. Optional Sarvam AI Saaras STT (for Tamil / Tanglish code-mixed speech when SARVAM_API_KEY is set)
    if settings.SARVAM_API_KEY and settings.STT_PROVIDER in ("auto", "sarvam"):
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                with working_audio.open("rb") as f:
                    files = {"file": (working_audio.name, f, "audio/wav")}
                    data = {
                        "model": "saaras:v3",
                        "mode": "codemix" if language_mode in ("ta-en", "auto") else "transcribe",
                    }
                    resp = await client.post(
                        "https://api.sarvam.ai/speech-to-text",
                        headers={"api-subscription-key": settings.SARVAM_API_KEY},
                        data=data,
                        files=files,
                    )
                    resp.raise_for_status()
                    res = resp.json()
            text = (res.get("transcript") or "").strip()
            if text:
                segs = build_segments_from_text(text, total_duration=duration)
                return TranscriptionResult(
                    full_text=text,
                    language_detected=res.get("language_code") or language_mode,
                    provider="sarvam_saaras",
                    segments=segs,
                    duration_seconds=duration or (segs[-1].end_seconds if segs else 0.0),
                )
        except Exception:
            pass

    # 4. Optional local faster-whisper (if installed by user)
    if settings.STT_PROVIDER in ("auto", "local_whisper"):
        try:
            from faster_whisper import WhisperModel  # type: ignore

            model = WhisperModel(settings.LOCAL_WHISPER_MODEL, device="cpu", compute_type="int8")
            lang_arg = "ta" if language_mode == "ta" else ("en" if language_mode == "en" else None)
            seg_iter, info = model.transcribe(str(working_audio), language=lang_arg, vad_filter=True)
            segs = []
            for idx, s in enumerate(seg_iter):
                txt = s.text.strip()
                uncertain = getattr(s, "avg_logprob", -0.2) < -0.9
                segs.append(
                    SegmentData(
                        segment_index=idx,
                        start_seconds=round(s.start, 2),
                        end_seconds=round(s.end, 2),
                        speaker_label="Speaker 1",
                        text=txt,
                        confidence=0.85 if not uncertain else 0.45,
                        is_uncertain=uncertain,
                    )
                )
            full_text = "\n".join(s.text for s in segs)
            return TranscriptionResult(
                full_text=full_text,
                language_detected=getattr(info, "language", language_mode),
                provider="faster_whisper_local",
                segments=segs,
                duration_seconds=getattr(info, "duration", duration),
            )
        except ImportError:
            pass
        except Exception:
            pass

    # 5. Honest fallback when audio file has no configured speech engine (never invent fake speech!)
    notice = (
        "[Unclear / Pending Transcription] Audio file saved securely, but no external STT API key "
        "(GROQ_API_KEY) or local Whisper engine is configured on this server. "
        "You can paste or edit the transcript manually below, use live microphone dictation (Web Speech / Android SpeechRecognizer), "
        "or configure GROQ_API_KEY in backend/.env and click Re-transcribe."
    )
    return TranscriptionResult(
        full_text=notice,
        language_detected=language_mode,
        provider="pending_stt_configuration",
        segments=[
            SegmentData(
                segment_index=0,
                start_seconds=0.0,
                end_seconds=duration,
                speaker_label="System",
                text=notice,
                confidence=0.0,
                is_uncertain=True,
            )
        ],
        duration_seconds=duration,
    )
