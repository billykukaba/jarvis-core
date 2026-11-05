"""Local speech recognition adapter.

The recognizer reads WAV bytes that FUNET already captured on the device.
It does not open a microphone. The bytes are not written to memory.
Vosk and vosk-model-small-fr-0.22 are Apache-2.0. The Windows SAPI
recognizer in local_senses stays in place for the paths that already use it.
"""

from __future__ import annotations

import io
import json
import os
import wave
from pathlib import Path
from typing import Any

_MODELS: dict[str, Any] = {}
_NAMES = {
    "fr": "vosk-model-small-fr-0.22",
    "en": "vosk-model-small-en-us-0.15",
}
_ENV = {"fr": "OMNI_VOSK_FR_MODEL", "en": "OMNI_VOSK_EN_MODEL"}


def engine_status() -> dict[str, Any]:
    return {
        "engine": "vosk",
        "license": "Apache-2.0",
        "fr_model": str(model_dir("fr") or ""),
        "en_model": str(model_dir("en") or ""),
        "fr_ready": model_dir("fr") is not None,
        "en_ready": model_dir("en") is not None,
        "opens_microphone": False,
        "audio_written": False,
    }


def model_dir(language: str) -> Path | None:
    lang = "en" if language.lower().startswith("en") else "fr"
    configured = os.environ.get(_ENV[lang], "").strip()
    roots = []
    if configured:
        roots.append(Path(configured))
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if local:
        roots.append(Path(local) / "omni-vosk" / _NAMES[lang])
    roots.append(Path(__file__).resolve().parents[1] / "models" / _NAMES[lang])
    for path in roots:
        if (path / "conf" / "model.conf").is_file() or (path / "am" / "final.mdl").is_file():
            return path
    return None


def transcribe_device_wav(data: bytes, *, language: str = "fr") -> dict[str, Any]:
    """Recognize one in-memory WAV. Returns no words when the engine is absent."""
    blank = _blank("engine_absent" if model_dir(language) is None else "no_speech")
    if model_dir(language) is None:
        return blank
    pcm = _pcm16k(data)
    if not pcm:
        blank["reason"] = "invalid_wav"
        return blank
    model = _model(language)
    if model is None:
        return blank
    import vosk

    recognizer = vosk.KaldiRecognizer(model, 16000)
    step = 8000
    for start in range(0, len(pcm), step):
        recognizer.AcceptWaveform(pcm[start : start + step])
    try:
        payload = json.loads(recognizer.FinalResult() or "{}")
    except json.JSONDecodeError:
        payload = {}
    text = " ".join(str(payload.get("text") or "").split())
    produced = bool(text)
    return {
        "transcript": text,
        "transcript_produced": produced,
        "confidence": 0.0,
        "source": "funet_microphone",
        "transcript_from_microphone": produced,
        "transcript_from_audio_model": produced,
        "server_microphone": False,
        "device_microphone": True,
        "engine": "vosk",
        "model": _NAMES["en" if language.lower().startswith("en") else "fr"],
        "license": "Apache-2.0",
        "invented": False,
        "samples_retained": False,
        "audio_written": False,
        "reason": "" if produced else "no_speech",
    }


def _model(language: str) -> Any | None:
    lang = "en" if language.lower().startswith("en") else "fr"
    cached = _MODELS.get(lang)
    if cached is not None:
        return cached
    folder = model_dir(lang)
    if folder is None:
        return None
    import vosk

    vosk.SetLogLevel(-1)
    loaded = vosk.Model(str(folder))
    _MODELS[lang] = loaded
    return loaded


def _pcm16k(data: bytes) -> bytes:
    if len(data) < 44 or not data.startswith(b"RIFF"):
        return b""
    try:
        with wave.open(io.BytesIO(data), "rb") as opened:
            channels = opened.getnchannels()
            width = opened.getsampwidth()
            rate = opened.getframerate()
            frames = opened.readframes(opened.getnframes())
    except (wave.Error, EOFError):
        return b""
    if not frames or width not in {1, 2, 4} or channels < 1 or rate < 8000:
        return b""
    import audioop

    if width != 2:
        frames = audioop.lin2lin(frames, width, 2)
    if channels > 1:
        frames = audioop.tomono(frames, 2, 0.5, 0.5)
    if rate != 16000:
        frames, _ = audioop.ratecv(frames, 2, 1, rate, 16000, None)
    return frames


def _blank(reason: str) -> dict[str, Any]:
    return {
        "transcript": "",
        "transcript_produced": False,
        "confidence": 0.0,
        "source": "funet_microphone",
        "transcript_from_microphone": False,
        "transcript_from_audio_model": False,
        "server_microphone": False,
        "device_microphone": True,
        "engine": "vosk",
        "invented": False,
        "samples_retained": False,
        "audio_written": False,
        "reason": reason,
    }
