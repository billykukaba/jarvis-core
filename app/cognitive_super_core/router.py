"""HTTP entry for the existing cognitive kernel.

The router stores the kernel supplied by the caller and delegates.
Call turns use that same kernel. They do not construct a second one.
"""

from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.cognitive_super_core.call_signal import drop_session, put_signal, read_signal
from app.cognitive_super_core.calls import OmniCall
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.schemas import CycleRequest, MissionControlRequest

cognitive_super_core_router = APIRouter(tags=["OMNI Cognitive Super-Core"])

_kernel: CognitiveSuperCore | None = None
_CALLS: dict[str, OmniCall] = {}


def set_kernel(kernel: CognitiveSuperCore | None) -> None:
    global _kernel
    _kernel = kernel


def _kernel_or_404() -> CognitiveSuperCore:
    if _kernel is None:
        raise HTTPException(status_code=503, detail="kernel_not_set")
    return _kernel


def _mission_or_404(mission: Any) -> dict[str, Any]:
    if mission is None:
        raise HTTPException(status_code=404, detail="unknown_mission")
    return mission.as_dict()


@cognitive_super_core_router.post("/cognitive_super_core/cycle", summary="Run one cognitive cycle")
async def run_cycle(request: CycleRequest) -> dict[str, Any]:
    return _kernel_or_404().run_sync(request.to_cycle_input())


@cognitive_super_core_router.get(
    "/cognitive_super_core/capabilities",
    summary="List capabilities registered on the current kernel",
)
async def capabilities() -> dict[str, Any]:
    registry = _kernel_or_404().registry
    return {"capabilities": [item.as_dict() for item in registry.list_all()]}


@cognitive_super_core_router.post(
    "/cognitive_super_core/missions/{mission_id}/cancel",
    summary="Cancel a mission through the kernel",
)
async def cancel_mission(mission_id: str, request: MissionControlRequest) -> dict[str, Any]:
    mission = _kernel_or_404().missions.cancel(request.user_id, mission_id)
    return _mission_or_404(mission)


async def pause_mission(mission_id: str, request: MissionControlRequest) -> dict[str, Any]:
    mission = _kernel_or_404().missions.pause(request.user_id, mission_id)
    return _mission_or_404(mission)


async def resume_mission(mission_id: str, request: MissionControlRequest) -> dict[str, Any]:
    mission = _kernel_or_404().missions.resume(request.user_id, mission_id)
    return _mission_or_404(mission)


class CallTurnRequest(BaseModel):
    user_id: str
    kind: str = "audio"
    mic_authorized: bool = False
    camera_authorized: bool = False
    text: str = ""
    source: str = "text"
    listen: bool = False
    watch: bool = False
    image_base64: str = ""
    device_audio_base64: str = ""


def _call_core() -> CognitiveSuperCore:
    global _kernel
    if _kernel is None:
        from app.cognitive_super_core.memory_hub import central_port

        port = central_port()
        if port is None:
            raise HTTPException(status_code=503, detail="kernel_not_set")
        _kernel = CognitiveSuperCore(port)
    return _kernel


def _call_for(user_id: str) -> OmniCall:
    core = _call_core()
    current = _CALLS.get(user_id)
    if current is None or current.presence.core is not core:
        current = OmniCall(core, user_id)
        _CALLS[user_id] = current
    return current


def _mouth_timeline(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    marks = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        marks.append({
            "t_ms": item.get("t_ms"),
            "viseme": item.get("viseme") or "rest",
            "openness": item.get("openness"),
        })
    return marks


def _pack(result: dict[str, Any]) -> dict[str, Any]:
    heard = result.get("heard") if isinstance(result.get("heard"), dict) else {}
    mouth = result.get("mouth") if isinstance(result.get("mouth"), dict) else {}
    avatar = result.get("avatar") if isinstance(result.get("avatar"), dict) else {}
    wav = result.get("wav") if isinstance(result.get("wav"), (bytes, bytearray)) else b""
    frames = result.get("frames") if isinstance(result.get("frames"), list) else []
    public_frames = []
    for frame in frames:
        if not isinstance(frame, dict):
            continue
        public_frames.append({key: frame.get(key) for key in ("index", "t_ms", "width", "height", "faces", "invented")})
    return {
        "status": result.get("status"),
        "reason": result.get("reason") or heard.get("reason") or "",
        "reply": result.get("reply") or "",
        "transcript": heard.get("transcript") or "",
        "source": heard.get("source") or "",
        "invented": False,
        "transcript_from_microphone": bool(heard.get("transcript_from_microphone")),
        "server_microphone": bool(heard.get("server_microphone")),
        "device_microphone": bool(heard.get("device_microphone")),
        "visemes": mouth.get("visemes") or [],
        "timeline": _mouth_timeline(mouth.get("timeline")),
        "duration_ms": mouth.get("duration_ms") or 0,
        "from_waveform": bool(mouth.get("from_waveform")),
        "identity": avatar.get("identity", "emoji_jaune"),
        "human_body": False,
        "authorizes_action": False,
        "audio_base64": base64.b64encode(wav).decode("ascii") if wav else "",
        "audio_written": False,
        "recording": False,
        "webrtc": False,
        "mic_on": bool(result.get("mic_on")),
        "camera_on": bool(result.get("camera_on")),
        "frames": public_frames,
        "continuous": bool(result.get("continuous")),
        "video_realtime": bool(result.get("video_realtime")),
        "stored": False,
        "device_camera": bool(result.get("device_camera") or heard.get("device_camera")),
        "server_camera": bool(result.get("server_camera") or heard.get("server_camera")),
        "ocr_text": result.get("ocr_text") or "",
        "voice_name": result.get("voice_name") or "",
        "recognition_engine": heard.get("engine") or "",
        "recognition_fallback": bool(heard.get("recognition_fallback")),
    }


def _device_words(request: CallTurnRequest) -> tuple[str, str]:
    """Prefer a Vosk transcript of the device WAV. Device text is only the fallback."""
    supplied = request.text.strip()
    if request.device_audio_base64.strip() and request.source == "funet_microphone":
        from app.cognitive_super_core.engines.open_stt import transcribe_device_wav
        from app.privacy.guards import accept_multimodal

        gate = accept_multimodal(audio_base64=request.device_audio_base64)
        if gate["audio_accepted"]:
            try:
                raw = base64.b64decode(request.device_audio_base64, validate=False)
            except Exception:
                raw = b""
            heard = transcribe_device_wav(raw)
            if heard.get("transcript_produced"):
                return str(heard["transcript"]), "vosk"
        if supplied:
            return supplied, "device_text_fallback"
        return "", ""
    if supplied and request.source == "funet_microphone":
        return supplied, "funet_speech_to_text"
    return supplied, ""


def _device_frame_turn(call: OmniCall, request: CallTurnRequest) -> dict[str, Any]:
    """One still from the FUNET device. The server camera and microphone stay closed."""
    from app.privacy.guards import accept_multimodal

    gate = accept_multimodal(image_base64=request.image_base64)
    if not gate["image_accepted"]:
        view = call._view("camera_error")
        view["device_camera"] = False
        view["server_camera"] = False
        view["image_bytes_stored"] = False
        return view
    try:
        raw = base64.b64decode(request.image_base64, validate=False)
    except Exception:
        raw = b""
    words, engine = _device_words(request)
    question = words or "Décris cette image."
    result = call.read_image(raw, question, play=False)
    spoken = bool(words) and request.source == "funet_microphone"
    result["heard"] = {
        "transcript": words,
        "transcript_produced": spoken,
        "source": "funet_microphone" if spoken else "funet_camera",
        "transcript_from_microphone": spoken,
        "transcript_from_audio_model": engine == "vosk",
        "server_microphone": False,
        "device_microphone": spoken,
        "device_camera": True,
        "server_camera": False,
        "engine": engine or "funet_device_camera",
        "recognition_fallback": engine == "device_text_fallback",
        "invented": False,
        "samples_retained": False,
        "audio_written": False,
    }
    result["device_camera"] = True
    result["server_camera"] = False
    result["image_bytes_stored"] = False
    result["stored"] = False
    result.pop("seen", None)
    return result


def _device_audio_turn(call: OmniCall, request: CallTurnRequest) -> dict[str, Any]:
    """Device WAV goes through the local recognizer, then the existing cycle."""
    try:
        raw = base64.b64decode(request.device_audio_base64, validate=False)
    except Exception:
        raw = b""
    if len(request.device_audio_base64) > 3_500_000 or len(raw) < 44:
        if request.text.strip():
            return _fallback_transcript(call, request.text)
        view = call._view("listening")
        view["heard"] = {
            "transcript": "",
            "transcript_produced": False,
            "source": "funet_microphone",
            "server_microphone": False,
            "device_microphone": True,
            "reason": "invalid_audio",
            "invented": False,
            "samples_retained": False,
            "audio_written": False,
        }
        return view
    result = call.accept_device_audio(raw, play=False)
    heard = result.get("heard") if isinstance(result.get("heard"), dict) else {}
    if not heard.get("transcript_produced") and request.text.strip():
        return _fallback_transcript(call, request.text)
    if isinstance(heard, dict) and heard.get("transcript_produced"):
        heard["recognition_fallback"] = False
    return result


def _fallback_transcript(call: OmniCall, text: str) -> dict[str, Any]:
    """Device text used only because the WAV produced no Vosk transcript."""
    result = call.accept_device_transcript(text, play=False)
    heard = result.get("heard")
    if isinstance(heard, dict):
        heard["engine"] = "device_text_fallback"
        heard["recognition_fallback"] = True
        heard["transcript_from_audio_model"] = False
    return result


@cognitive_super_core_router.post("/cognitive_super_core/call/turn", summary="One authorized turn of a local OMNI call")
async def call_turn(request: CallTurnRequest) -> dict[str, Any]:
    call = _call_for(request.user_id)
    if not call.active:
        started = call.start(
            request.kind,
            mic_authorized=request.mic_authorized,
            camera_authorized=request.camera_authorized,
        )
        if started.get("status") == "blocked":
            return _pack(started)
    device_frame = bool(request.image_base64.strip())
    device_audio = bool(request.device_audio_base64.strip())
    watched = None
    if request.watch and not device_frame and not device_audio and call.kind == "video" and call.camera_on:
        watched = call.watch(frames=2)
    if device_frame and not request.camera_authorized:
        result = call._closed("camera_permission_required")
        result["device_camera"] = False
        result["server_camera"] = False
    elif device_frame:
        result = _device_frame_turn(call, request)
    elif device_audio and request.source == "funet_microphone":
        result = _device_audio_turn(call, request)
    elif request.listen and not request.text.strip():
        result = call.hear_microphone(timeout_ms=1600, play=False)
        if isinstance(result.get("heard"), dict):
            result["heard"]["server_microphone"] = True
            result["heard"]["device_microphone"] = False
    elif request.text.strip() and request.source == "funet_microphone":
        result = call.accept_device_transcript(request.text, play=False)
    elif request.text.strip():
        result = call.submit_text(request.text, play=False)
        if isinstance(result.get("heard"), dict):
            source = request.source if request.source in {"text", "funet_microphone", "wav"} else "text"
            result["heard"]["source"] = source
            result["heard"]["transcript_from_microphone"] = False
            result["heard"]["transcript_from_audio_model"] = False
    else:
        result = call._view("listening")
    if watched is not None:
        result["frames"] = watched.get("frames") or []
        result["continuous"] = watched.get("continuous")
        result["video_realtime"] = watched.get("video_realtime")
    return _pack(result)


class CallSignalRequest(BaseModel):
    user_id: str = ""
    session_id: str = ""
    role: str = ""
    payload: str = ""


@cognitive_super_core_router.get(
    "/cognitive_super_core/call/media_status",
    summary="Honest WebRTC capability flags for this process",
)
async def call_media_status() -> dict[str, Any]:
    """Library presence only. This does not open a peer or claim two devices."""
    from app.cognitive_super_core.engines.webrtc_media import library_status

    status = library_status()
    return {
        **status,
        "signaling": True,
        "webrtc_media": False,
        "two_devices": False,
        "turn_configured": False,
        "recording": False,
        "audio_written": False,
    }


@cognitive_super_core_router.post("/cognitive_super_core/call/signal", summary="Store one signaling payload")
async def call_signal_put(request: CallSignalRequest) -> dict[str, Any]:
    """Mailbox only. A stored offer is not a media connection."""
    return put_signal(request.user_id, request.session_id, request.role, request.payload)


@cognitive_super_core_router.post("/cognitive_super_core/call/signal/read", summary="Read one signaling payload")
async def call_signal_read(request: CallSignalRequest) -> dict[str, Any]:
    return read_signal(request.user_id, request.session_id, request.role)


@cognitive_super_core_router.post("/cognitive_super_core/call/signal/drop", summary="Drop one signaling session")
async def call_signal_drop(request: CallSignalRequest) -> dict[str, Any]:
    drop_session(request.user_id, request.session_id)
    return {"dropped": True, "webrtc_media": False, "recording": False}


@cognitive_super_core_router.post("/cognitive_super_core/call/end", summary="Release a local OMNI call")
async def call_end(request: CallTurnRequest) -> dict[str, Any]:
    call = _CALLS.get(request.user_id)
    if call is None:
        return {"status": "idle", "active": False, "recording": False, "webrtc": False, "audio_written": False}
    ended = call.end()
    _CALLS.pop(request.user_id, None)
    return _pack(ended)
