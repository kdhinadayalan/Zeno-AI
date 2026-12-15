def validate_document_magic_bytes(ext: str, data: bytes) -> bool:
    """Validate uploaded document headers against expected magic bytes to block disguised binaries."""
    if not data:
        return False
    if ext == ".pdf":
        return data[:5] == b"%PDF-"
    if ext in (".docx", ".pptx", ".xlsx", ".xlsm"):
        return data[:4] == b"PK\x03\x04" or data[:4] == b"PK\x05\x06"
    if ext in (".txt", ".md", ".csv"):
        if b"\x00" in data[:4096]:
            return False
        try:
            data[:8192].decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    return False


def validate_media_magic_bytes(ext: str, data: bytes) -> bool:
    """Validate uploaded audio/video headers."""
    if not data:
        return False
    if ext in (".txt", ".md", ".srt", ".vtt"):
        return b"\x00" not in data[:4096]
    if ext == ".wav":
        return data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    if ext == ".avi":
        return data[:4] == b"RIFF"
    if ext == ".ogg":
        return data[:4] == b"OggS"
    if ext == ".flac":
        return data[:4] == b"fLaC"
    if ext in (".webm", ".mkv"):
        return data[:4] == b"\x1a\x45\xdf\xa3"
    if ext in (".mp4", ".m4a", ".mov"):
        return b"ftyp" in data[:32]
    if ext in (".mp3", ".aac"):
        return data[:3] == b"ID3" or (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)
    return True


def wrap_untrusted_evidence(label: str, text: str) -> str:
    """Wrap retrieved document/web/transcript content to isolate data from system instructions."""
    safe = text.replace("</untrusted_evidence>", "[/untrusted_evidence]")
    return f'<untrusted_evidence source="{label}">\n{safe}\n</untrusted_evidence>'
