"""Local audio and video session with the existing cognitive cycle.

This is one machine talking to OMNI. It is not a WebRTC peer connection.
The microphone and the camera stay closed until the caller authorizes them.
Nothing from the devices is written into permanent memory.
"""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.continuity import communication
from app.cognitive_super_core.local_senses import (
    capture_frame,
    listen_microphone,
    play_wav,
    purge_playback,
    speech_status,
    synthesize,
    transcribe_wav,
    visemes_for_wav,
    watch_camera,
)
from app.cognitive_super_core.presence import PresenceSession
from app.living_face.registry import present


class OmniCall:
    def __init__(self, core: Any, user_id: str) -> None:
        self.presence = PresenceSession(core, user_id)
        self.user_id = user_id
        self.kind = ""
        self.active = False
        self.mic_on = False
        self.camera_on = False
        self._generation = 0
        self._playing = False

    def start(self, kind: str, *, mic_authorized: bool, camera_authorized: bool = False) -> dict[str, Any]:
        if self.active:
            return self._view("already_active")
        if kind not in {"audio", "video"}:
            return self._closed("unknown_kind")
        if not mic_authorized:
            return self._closed("microphone_permission_required")
        if kind == "video" and not camera_authorized:
            return self._closed("camera_permission_required")
        self.kind = kind
        self.mic_on = True
        self.camera_on = kind == "video"
        self.active = True
        self.presence.start()
        return self._view("started")

    def mute(self) -> dict[str, Any]:
        if not self.active:
            return self._closed("no_call")
        self.mic_on = False
        return self._view("muted")

    def unmute(self) -> dict[str, Any]:
        if not self.active:
            return self._closed("no_call")
        self.mic_on = True
        return self._view("listening")

    def set_camera(self, enabled: bool) -> dict[str, Any]:
        if not self.active or self.kind != "video":
            return self._closed("camera_unavailable")
        self.camera_on = enabled
        return self._view("camera_on" if enabled else "camera_off")

    def hear_wav(self, data: bytes, *, play: bool = False) -> dict[str, Any]:
        if not self.active or not self.mic_on:
            return self._closed("microphone_off")
        heard = transcribe_wav(data, language=self._language())
        if not heard["transcript_produced"]:
            return {**self._view("listening"), "heard": heard, "cycle": None, "audio_generated": False}
        return self._respond(heard["transcript"], heard, play=play)

    def hear_microphone(self, timeout_ms: int = 1500, *, play: bool = False) -> dict[str, Any]:
        if not self.active or not self.mic_on:
            return self._closed("microphone_off")
        heard = listen_microphone(language=self._language(), timeout_ms=timeout_ms)
        if not heard["transcript_produced"]:
            return {**self._view("listening"), "heard": heard, "cycle": None, "audio_generated": False}
        return self._respond(heard["transcript"], heard, play=play)

    def submit_text(self, text: str, *, play: bool = False) -> dict[str, Any]:
        if not self.active:
            return self._closed("no_call")
        supplied = {
            "transcript": text.strip(),
            "transcript_produced": bool(text.strip()),
            "source": "text",
            "transcript_from_microphone": False,
            "transcript_from_audio_model": False,
            "engine": "",
            "invented": False,
            "samples_retained": False,
            "audio_written": False,
        }
        return self._respond(text, supplied, play=play)

    def accept_device_audio(self, data: bytes, *, play: bool = False) -> dict[str, Any]:
        """WAV captured by the FUNET device. This process does not open a microphone."""
        if not self.active or not self.mic_on:
            return self._closed("microphone_off")
        from app.cognitive_super_core.engines.open_stt import transcribe_device_wav

        heard = transcribe_device_wav(data, language=self._language())
        heard["recognition_fallback"] = False
        if not heard["transcript_produced"]:
            return {**self._view("listening"), "heard": heard, "cycle": None, "audio_generated": False}
        return self._respond(heard["transcript"], heard, play=play)

    def accept_device_transcript(self, text: str, *, play: bool = False) -> dict[str, Any]:
        """Words already recognized on the FUNET device. The server microphone stays closed."""
        if not self.active:
            return self._closed("no_call")
        supplied = {
            "transcript": text.strip(),
            "transcript_produced": bool(text.strip()),
            "source": "funet_microphone",
            "transcript_from_microphone": True,
            "transcript_from_audio_model": False,
            "server_microphone": False,
            "device_microphone": True,
            "engine": "funet_speech_to_text",
            "recognition_fallback": False,
            "invented": False,
            "samples_retained": False,
            "audio_written": False,
        }
        return self._respond(text, supplied, play=play)

    def watch(self, frames: int = 2) -> dict[str, Any]:
        if not self.active or self.kind != "video" or not self.camera_on:
            return {**self._closed("camera_off"), "stored": False, "continuous": False, "video_realtime": False}
        seen = watch_camera(frames=frames)
        realtime = bool(seen.get("video_realtime"))
        continuous = bool(seen.get("continuous"))
        seen.update(self._view("camera_on" if seen.get("opened") else "camera_error"))
        seen["video_realtime"] = realtime
        seen["continuous"] = continuous
        seen["webrtc"] = False
        seen["stored"] = False
        seen["image_bytes_stored"] = False
        return seen

    def read_image(self, image: bytes, question: str, *, play: bool = False) -> dict[str, Any]:
        if not self.active:
            return self._closed("no_call")
        seen = self.presence.see(image, question, authorized=True, remember=False)
        cycle = seen.get("cycle") if isinstance(seen.get("cycle"), dict) else None
        reply = str(cycle.get("user_visible") or "") if cycle else ""
        voiced = self._voice_for(reply, seen, play=play) if reply else {}
        avatar = voiced.get("avatar") if isinstance(voiced.get("avatar"), dict) else {}
        return {
            "seen": seen,
            "cycle": cycle,
            "reply": reply,
            "ocr_text": seen.get("ocr_text", ""),
            "ocr_confidence": seen.get("ocr_confidence"),
            "ocr_source": seen.get("ocr_source", ""),
            "ocr_words": seen.get("ocr_words", []),
            "stored": False,
            "image_bytes_stored": False,
            "invented": False,
            "webrtc": False,
            "authorizes_action": False,
            "audio_generated": bool(voiced.get("audio_generated")),
            "wav": voiced.get("wav", b""),
            "wav_header": voiced.get("wav_header", ""),
            "voice_name": voiced.get("voice_name", ""),
            "mouth": voiced.get("mouth"),
            "avatar": avatar,
            "human_body": False,
        }

    def look(self, question: str = "") -> dict[str, Any]:
        if not self.active or self.kind != "video" or not self.camera_on:
            return {**self._closed("camera_off"), "stored": False, "image_bytes_stored": False}
        frame = capture_frame()
        png = frame.get("png") or b""
        frame["png"] = b""
        if not png:
            return {
                **self._view("camera_on"),
                "camera_opened": False,
                "reason": frame.get("reason") or "no_frame",
                "stored": False,
                "image_bytes_stored": False,
                "objects": [],
                "invented": False,
            }
        seen = self.presence.see(png, question, authorized=True, remember=False)
        return {
            **self._view("camera_on"),
            "camera_opened": True,
            "width": frame.get("width"),
            "height": frame.get("height"),
            "objects": seen.get("objects", []),
            "ocr_text": seen.get("ocr_text", ""),
            "measured": seen.get("measured"),
            "cycle": seen.get("cycle"),
            "stored": False,
            "image_bytes_stored": False,
            "invented": False,
            "video_realtime": False,
        }

    def interrupt(self, text: str = "", *, play: bool = False) -> dict[str, Any]:
        self._generation += 1
        stopped = purge_playback()
        self._playing = False
        follow = self.presence.interrupt(text)
        spoken = None
        if text.strip() and follow.get("follow"):
            spoken = self._voice_for(
                str(follow["follow"]["cycle"].get("user_visible") or ""),
                follow["follow"],
                play=play,
            )
        return {
            "interrupted": True,
            "audio_stopped": stopped["audio_stopped"],
            "overlap": False,
            "avatar": follow["avatar"],
            "follow": spoken or follow.get("follow"),
            "samples_retained": False,
            "audio_written": False,
        }

    def end(self) -> dict[str, Any]:
        self._generation += 1
        purge_playback()
        self._playing = False
        self.mic_on = False
        self.camera_on = False
        self.active = False
        self.kind = ""
        if self.presence.state != "IDLE":
            self.presence.stop()
        return self._view("ended")

    def _respond(self, text: str, heard: dict[str, Any], *, play: bool) -> dict[str, Any]:
        spoken = self.presence.say(text)
        if spoken.get("status") == "error":
            return {**self._view("error"), "heard": heard, "cycle": None, "audio_generated": False}
        reply = str(spoken.get("cycle", {}).get("user_visible") or "")
        voiced = self._voice_for(reply, spoken, play=play)
        voiced["heard"] = heard
        return voiced

    def _voice_for(self, reply: str, spoken: dict[str, Any], *, play: bool) -> dict[str, Any]:
        settings = self.presence.voice()
        generation = self._generation
        audio = synthesize(
            reply,
            voice_id=str(settings["voice_id"]),
            language=str(settings["language"]),
            rate=float(settings["rate"]),
        )
        if generation != self._generation:
            return {**self._view("interrupted"), "audio_generated": False, "audio_stopped": True, "overlap": False}
        mouth = visemes_for_wav(audio.get("wav") or b"", reply)
        face = present({
            "profile": communication(self.presence.core, self.user_id)["profile"],
            "text": reply,
            "speaking": bool(mouth.get("visemes")),
            "visemes": mouth.get("visemes") or [],
            "audio_ms": mouth.get("duration_ms") or audio.get("duration_ms") or 0,
            "video_ms": mouth.get("duration_ms") or audio.get("duration_ms") or 0,
            "listening": False,
            "situation": "confirmation" if spoken.get("avatar", {}).get("state") == "confirmation" else "",
        })
        played = False
        if play and audio.get("audio_generated") and generation == self._generation:
            self._playing = True
            played = play_wav(audio["wav"])["played"]
            if generation != self._generation:
                purge_playback()
                played = False
        self._playing = played
        wav = audio.get("wav") or b""
        return {
            **self._view("speaking" if audio.get("audio_generated") else "text_only"),
            "cycle": spoken.get("cycle"),
            "reply": reply,
            "audio_generated": bool(audio.get("audio_generated")),
            "audio_played": played,
            "audio_written": False,
            "samples_retained": False,
            "wav_bytes": len(wav),
            "wav": wav,
            "wav_header": wav[:4].decode("ascii", errors="replace") if wav.startswith(b"RIFF") else "",
            "duration_ms": audio.get("duration_ms", 0),
            "rms": audio.get("rms", 0.0),
            "voice_name": audio.get("voice", {}).get("voice_name", ""),
            "voice_gender": audio.get("voice", {}).get("gender", ""),
            "voice_substituted": audio.get("voice", {}).get("substituted", False),
            "synthesis_engine": audio.get("engine", ""),
            "mouth": mouth,
            "avatar": face["result"],
            "authorizes_action": False,
            "overlap": False,
            "webrtc": False,
        }

    def _language(self) -> str:
        return str(self.presence.voice()["language"] or "fr")

    def _view(self, status: str) -> dict[str, Any]:
        engines = speech_status()
        listening = self.active and self.mic_on and not self._playing
        face = present({
            "profile": communication(self.presence.core, self.user_id)["profile"],
            "listening": listening,
            "speaking": self._playing,
        })
        return {
            "status": status,
            "kind": self.kind,
            "active": self.active,
            "state": self.presence.state,
            "mic_on": self.mic_on,
            "camera_on": self.camera_on,
            "indicator_mic": self.active and self.mic_on,
            "indicator_camera": self.active and self.camera_on,
            "recording": False,
            "samples_retained": False,
            "audio_written": False,
            "image_bytes_stored": False,
            "webrtc": False,
            "video_realtime": False,
            "synthesis_connected": engines["synthesis_connected"],
            "recognition_connected": engines["recognition_connected"],
            "whisper_connected": False,
            "piper_connected": False,
            "avatar": face["result"],
        }

    def _closed(self, reason: str) -> dict[str, Any]:
        view = self._view("blocked")
        view["reason"] = reason
        view["camera_opened"] = False
        return view
