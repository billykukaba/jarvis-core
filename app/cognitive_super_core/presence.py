"""Voice, avatar, and vision session on the existing cognitive cycle.

Recognition is reported connected only when the wired Vosk FR adapter is ready.
Whisper and Piper packages may appear in `installed` but stay disconnected until
A11. Audio samples and image bytes are not stored. A transcript is never invented
from silence or from an absent recognizer.
"""

from __future__ import annotations

import importlib.util
import io
from typing import Any

from app.cognitive_super_core.contracts import MemoryStatus
from app.cognitive_super_core.continuity import communication, save_communication
from app.cognitive_super_core.local_senses import (
    detect_faces,
    detect_objects,
    face_status,
    object_status,
    ocr_status,
    read_text,
)
from app.cognitive_super_core.orchestration import CycleInput
from app.living_face.registry import present

_VOICES = {"omni-claire", "omni-basse", "omni-neutre"}
_STATES = {
    "OFFLINE": {"IDLE"},
    "IDLE": {"LISTENING", "PROCESSING", "ERROR", "OFFLINE"},
    "LISTENING": {"THINKING", "PROCESSING", "IDLE", "INTERRUPTED", "ERROR", "OFFLINE"},
    "THINKING": {"SPEAKING", "ERROR", "INTERRUPTED", "OFFLINE"},
    "SPEAKING": {"INTERRUPTED", "IDLE", "LISTENING", "ERROR", "OFFLINE"},
    "INTERRUPTED": {"LISTENING", "THINKING", "IDLE"},
    "PROCESSING": {"IDLE", "LISTENING", "ERROR"},
    "ERROR": {"IDLE", "LISTENING"},
}
_SPEECH_FLOOR = 0.02


def engines() -> dict[str, Any]:
    ocr = ocr_status()
    faces = face_status()
    objects = object_status()
    try:
        from app.cognitive_super_core.engines.open_stt import engine_status as vosk_status

        vosk = vosk_status()
    except Exception:
        vosk = {"fr_ready": False}
    vosk_ready = bool(vosk.get("fr_ready"))
    found = {
        "whisper": _installed("whisper"),
        "piper": _installed("piper"),
        "opencv": _installed("cv2"),
        "paddleocr": _installed("paddleocr"),
        "tesseract": bool(ocr["connected"]),
        "pillow": _installed("PIL"),
        "yunet": bool(faces["connected"]),
        "yolox": bool(objects["connected"]),
        "vosk_fr": vosk_ready,
    }
    # Installed package != wired adapter. Whisper/Piper stay disconnected until A11.
    return {
        "installed": found,
        "speech_recognition_connected": vosk_ready,
        "speech_synthesis_connected": False,
        "whisper_connected": False,
        "piper_connected": False,
        "face_detection_connected": bool(faces["connected"]),
        "object_detection_connected": bool(objects["connected"]),
        "ocr_connected": bool(ocr["connected"]),
        "tesseract_version": ocr["version"],
        "tesseract_languages": ocr["languages"],
        "video_realtime": False,
        "olmo_connected": False,
        "models_called": False,
    }


class PresenceSession:
    def __init__(self, core: Any, user_id: str) -> None:
        self.core = core
        self.user_id = user_id
        self.state = "IDLE"
        self._cancelled = False

    def start(self) -> dict[str, Any]:
        self._move("LISTENING")
        return self._status(started=True)

    def stop(self) -> dict[str, Any]:
        self._cancelled = True
        self._move("IDLE")
        return self._status(started=False)

    def activity(self, samples: list[float]) -> dict[str, Any]:
        if self.state == "OFFLINE":
            return self._fail("offline")
        energy = _rms(samples)
        speech = energy >= _SPEECH_FLOOR
        if self.state == "IDLE":
            self._move("LISTENING")
        return {
            "speech": speech,
            "silence": not speech,
            "energy": round(energy, 4),
            "end_of_turn": not speech and energy == 0 and len(samples) > 0,
            "transcript_produced": False,
            "samples_retained": False,
            "audio_written": False,
            "engine_connected": engines()["speech_recognition_connected"],
            "invented": False,
        }

    def say(self, text: str) -> dict[str, Any]:
        if self.state == "SPEAKING":
            self._move("INTERRUPTED")
        if self.state in {"OFFLINE", "ERROR", "INTERRUPTED"}:
            self._move("IDLE")
        if self.state == "IDLE":
            self._move("LISTENING")
        self._move("THINKING")
        cleaned = text.strip()
        if not cleaned:
            self._move("ERROR")
            self._move("IDLE")
            return self._fail("empty")
        self._cancelled = False
        cycle = self.core.run_sync(CycleInput(utterance=cleaned, user_id=self.user_id))
        if self._cancelled:
            self._move("INTERRUPTED")
            return self._fail("interrupted")
        self._move("SPEAKING")
        return self._spoken(cleaned, cycle)

    def interrupt(self, text: str = "") -> dict[str, Any]:
        self._cancelled = True
        if self.state == "SPEAKING":
            self._move("INTERRUPTED")
        elif self.state == "IDLE":
            self._move("LISTENING")
            self._move("INTERRUPTED")
        stopped = present({
            "interrupt": True,
            "profile": communication(self.core, self.user_id)["profile"],
            "listening": True,
        })
        follow = self.say(text) if text.strip() else None
        return {
            "interrupted": True,
            "audio_stopped": True,
            "audio_written": False,
            "overlap": False,
            "avatar": stopped["result"],
            "follow": follow,
        }

    def set_voice(
        self,
        *,
        voice_id: str = "",
        rate: float | None = None,
        tone: str = "",
        language: str = "",
    ) -> dict[str, Any]:
        profile_before = communication(self.core, self.user_id)["profile"]
        if voice_id and voice_id not in _VOICES:
            return {"accepted": False, "reason": "unknown_voice", "profile": profile_before}
        if rate is not None and not 0.5 <= float(rate) <= 1.5:
            return {"accepted": False, "reason": "rate_out_of_range", "profile": profile_before}
        if language:
            save_communication(self.core.genome, self.user_id, language=language)
        if voice_id:
            _replace_setting(self.core, self.user_id, "voice_id", voice_id)
        if rate is not None:
            _replace_setting(self.core, self.user_id, "voice_rate", str(rate))
        if tone:
            _replace_setting(self.core, self.user_id, "voice_tone", tone)
        current = self.voice()
        current["accepted"] = True
        current["profile"] = communication(self.core, self.user_id)["profile"]
        current["profile_changed"] = current["profile"] != profile_before
        return current

    def voice(self) -> dict[str, Any]:
        settings = communication(self.core, self.user_id)
        return {
            "voice_id": _latest(self.core, self.user_id, "voice_id") or "omni-claire",
            "voice_default_feminine": True,
            "rate": float(_latest(self.core, self.user_id, "voice_rate") or 1.0),
            "tone": _latest(self.core, self.user_id, "voice_tone") or "calme",
            "language": settings["language"],
            "profile": settings["profile"],
            "audio_written": False,
            "engine_connected": engines()["speech_synthesis_connected"],
        }

    def see(
        self,
        image: bytes,
        question: str = "",
        *,
        authorized: bool = False,
        remember: bool = False,
    ) -> dict[str, Any]:
        if not authorized:
            return {
                "status": "blocked",
                "reason": "permission_required",
                "stored": False,
                "invented": False,
            }
        if self.state == "SPEAKING":
            self._move("INTERRUPTED")
        if self.state in {"INTERRUPTED", "ERROR", "OFFLINE"}:
            self._move("IDLE")
        if self.state == "IDLE":
            self._move("LISTENING")
        self._move("PROCESSING")
        measured = _measure(image)
        if not measured["readable"]:
            self._move("ERROR")
            self._move("IDLE")
            cycle = None
            if question.strip():
                cycle = self.core.run_sync(CycleInput(
                    utterance=question.strip(),
                    user_id=self.user_id,
                    signals={"visual_text": _visual_signal(error=True, reason="unreadable_image")},
                ))
            return {
                "status": "error",
                "reason": "unreadable_image",
                "stored": False,
                "invented": False,
                "ocr_text": "",
                "ocr_confidence": None,
                "ocr_connected": ocr_status()["connected"],
                "ocr_error": False,
                "ocr_source": "",
                "cycle": cycle,
            }
        note = f"{measured['format']} {measured['width']}x{measured['height']}"
        faces = detect_faces(image)
        detected = detect_objects(image)
        ocr = read_text(image)
        stored = False
        if remember:
            self.core.remember_text(
                self.user_id,
                note,
                kind="episodic",
                subject="image",
                predicate="visual_note",
                obj=note,
                source="user",
                status=MemoryStatus.CONFIRMED.value,
                importance=0.4,
            )
            stored = True
        cycle = None
        if question.strip():
            cycle = self.core.run_sync(CycleInput(
                utterance=question.strip(),
                user_id=self.user_id,
                signals={"visual_text": _visual_signal(ocr)},
            ))
        self._move("IDLE")
        return {
            "status": "ok",
            "measured": measured,
            "objects": faces["objects"],
            "faces": faces["objects"],
            "face_detection_connected": faces["connected"],
            "detected_objects": detected["objects"],
            "object_detection_error": detected["error"],
            "object_detection_reason": detected["reason"],
            "ocr_text": ocr["text"],
            "ocr_confidence": ocr["confidence"],
            "ocr_words": ocr["words"],
            "ocr_connected": ocr["connected"],
            "ocr_error": ocr["error"],
            "ocr_reason": ocr["reason"],
            "ocr_source": ocr["source"],
            "ocr_languages": ocr["languages"],
            "object_detection_connected": detected["connected"],
            "description": _visual_description(note, faces, detected),
            "uncertain": [],
            "invented": False,
            "stored": stored,
            "image_bytes_stored": False,
            "cycle": cycle,
            "video_realtime": False,
        }

    def compare_frames(self, first: bytes, second: bytes) -> dict[str, Any]:
        left = _measure(first)
        right = _measure(second)
        changed = left.get("width") != right.get("width") or left.get("height") != right.get("height") or left.get("luminance") != right.get("luminance")
        return {
            "readable": left["readable"] and right["readable"],
            "changed": changed,
            "details_invented": False,
            "video_realtime": False,
        }

    def _spoken(self, heard: str, cycle: dict[str, Any]) -> dict[str, Any]:
        settings = communication(self.core, self.user_id)
        sensitive = any(token in heard.casefold() for token in ("publie", "supprime", "envoie", "paie"))
        face = present({
            "profile": settings["profile"],
            "text": str(cycle.get("user_visible") or ""),
            "speaking": True,
            "listening": False,
            "situation": "confirmation" if sensitive else "",
            "thinking": False,
        })
        return {
            "status": "ok",
            "state": self.state,
            "heard": heard,
            "transcript_produced": True,
            "transcript_from_audio_model": False,
            "language": settings["language"],
            "lexicon_guess": _lexicon(heard),
            "cycle": cycle,
            "voice": self.voice(),
            "audio_written": False,
            "engine_connected": engines()["speech_synthesis_connected"],
            "avatar": face["result"],
            "overlap": False,
            "authorizes_action": False,
        }

    def _move(self, target: str) -> None:
        if target not in _STATES.get(self.state, set()):
            raise RuntimeError(f"illegal_avatar_transition:{self.state}:{target}")
        self.state = target

    def _status(self, *, started: bool) -> dict[str, Any]:
        return {"state": self.state, "started": started, "audio_written": False, "samples_retained": False}

    def _fail(self, reason: str) -> dict[str, Any]:
        return {"status": "error", "reason": reason, "state": self.state, "audio_written": False, "invented": False}


def _visual_description(note: str, faces: dict[str, Any], detected: dict[str, Any]) -> str:
    if not faces.get("connected"):
        face_part = "Le détecteur de visages n'est pas disponible."
    else:
        count = len(faces.get("objects") or [])
        face_part = "Aucun visage détecté." if count == 0 else f"{count} visage(s) détecté(s)."
    if not detected.get("connected"):
        object_part = "Le détecteur d'objets n'est pas disponible."
    else:
        certain = [str(item.get("category") or "") for item in detected.get("objects") or [] if item.get("certain")]
        object_part = (
            "Objets retenus : " + ", ".join(name for name in certain if name) + "."
            if certain
            else "Aucun objet général n'est retenu comme certain."
        )
    return f"Image {note}. {face_part} {object_part}"


def _installed(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _rms(samples: list[float]) -> float:
    values = [float(item) for item in samples if isinstance(item, (int, float))]
    if not values:
        return 0.0
    return (sum(item * item for item in values) / len(values)) ** 0.5


def _lexicon(text: str) -> dict[str, Any]:
    lowered = text.casefold()
    french = sum(token in lowered for token in ("bonjour", "prépare", "prepare", "merci", "le ", "la "))
    english = sum(token in lowered for token in ("hello", "please", "the ", "what "))
    if french == 0 and english == 0:
        return {"language": "", "detected": False, "by_model": False}
    return {
        "language": "fr" if french >= english else "en",
        "detected": True,
        "by_model": False,
        "confidence": 0.4,
    }


def _latest(core: Any, user_id: str, predicate: str) -> str:
    found = [
        entry
        for entry in core.genome.list_entries(user_id)
        if entry.predicate == predicate and entry.status == MemoryStatus.CONFIRMED.value
    ]
    if not found:
        return ""
    found.sort(key=lambda entry: entry.timestamp)
    return found[-1].obj


def _replace_setting(core: Any, user_id: str, predicate: str, value: str) -> None:
    for entry in core.genome.list_entries(user_id):
        if entry.predicate == predicate and entry.status == MemoryStatus.CONFIRMED.value and entry.obj != value:
            entry.status = MemoryStatus.OUTDATED.value
            core.genome.add(user_id, entry)
    if _latest(core, user_id, predicate) == value:
        return
    core.remember_text(
        user_id,
        value,
        subject="user",
        predicate=predicate,
        obj=value,
        source="user",
        status=MemoryStatus.CONFIRMED.value,
        importance=0.5,
    )


def _visual_signal(ocr: dict[str, Any] | None = None, *, error: bool = False, reason: str = "") -> dict[str, Any]:
    observed = ocr or {}
    return {
        "text": str(observed.get("text") or ""),
        "confidence": observed.get("confidence"),
        "words": list(observed.get("words") or []),
        "source": str(observed.get("source") or ""),
        "error": error or bool(observed.get("error")),
        "reason": reason or str(observed.get("reason") or ""),
        "temporary": True,
    }


def _measure(image: bytes) -> dict[str, Any]:
    if not image:
        return {"readable": False, "invented": False}
    if not _installed("PIL"):
        return _png_header(image)
    try:
        from PIL import Image
    except ImportError:
        return _png_header(image)
    try:
        with Image.open(io.BytesIO(image)) as opened:
            opened.load()
            width, height = opened.size
            grayscale = opened.convert("L")
            reader = getattr(grayscale, "get_flattened_data", grayscale.getdata)
            pixels = list(reader())
    except Exception:
        return {"readable": False, "invented": False}
    luminance = round(sum(pixels) / len(pixels), 2) if pixels else 0.0
    return {
        "readable": True,
        "format": "image",
        "width": width,
        "height": height,
        "luminance": luminance,
        "objects": [],
        "invented": False,
    }


def _png_header(image: bytes) -> dict[str, Any]:
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) < 24:
        return {"readable": False, "invented": False}
    return {
        "readable": True,
        "format": "png",
        "width": int.from_bytes(image[16:20], "big"),
        "height": int.from_bytes(image[20:24], "big"),
        "luminance": None,
        "objects": [],
        "invented": False,
    }
