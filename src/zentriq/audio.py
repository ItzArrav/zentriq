"""Free voice audio pipeline: edge-tts synthesis + Groq Whisper transcription."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import httpx

from .config import get_settings


async def synthesize(text: str, voice: str | None = None) -> bytes:
    try:
        import edge_tts
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            "edge-tts is not installed. Run: pip install edge-tts"
        ) from exc
    settings = get_settings()
    speaker = voice or settings.voice_tts_voice
    handle = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    handle.close()
    path = Path(handle.name)
    try:
        communicate = edge_tts.Communicate(text=text, voice=speaker)
        await communicate.save(str(path))
        return path.read_bytes()
    except Exception as edge_error:  # noqa: BLE001 - fall back to local espeak
        espeak = shutil.which("espeak-ng") or shutil.which("espeak")
        if not espeak:
            raise RuntimeError(
                "edge-tts failed and espeak-ng is not installed"
            ) from edge_error
        wav = path.with_suffix(".wav")
        try:
            subprocess.run(
                [espeak, "-v", "en-us", "-w", str(wav), text],
                check=True,
                capture_output=True,
                timeout=30,
            )
            return wav.read_bytes()
        finally:
            wav.unlink(missing_ok=True)
    finally:
        path.unlink(missing_ok=True)


def audio_mime(data: bytes) -> str:
    if data[:4] == b"RIFF":
        return "audio/wav"
    return "audio/mpeg"


async def transcribe(audio: bytes, filename: str = "reply.mp3") -> str | None:
    """Groq/OpenAI-compatible Whisper transcription. Returns None when unconfigured."""
    settings = get_settings()
    if not settings.groq_api_key:
        return None
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            files={"file": (filename, audio, "audio/mpeg")},
            data={"model": "whisper-large-v3"},
        )
    if response.status_code >= 400:
        return None
    return str(response.json().get("text") or "").strip() or None
