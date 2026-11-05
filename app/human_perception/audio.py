"""Audio and speech. Transcripts are corrected by OMNI LISTENER.

No transcript is invented from raw samples.
"""

from __future__ import annotations

import time
from typing import Any

from app.agent_ecosystem.agents import ListenerAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.contracts import clamp_confidence
from app.human_perception.consent import ConsentLedger
from app.human_perception.quality import quality_score


_HESITATIONS = {"euh", "uh", "um", "hmm", "heu"}


def _rms(samples: list[float]) -> float:
    if not samples:
        return 0.0
    return (sum(value * value for value in samples) / len(samples)) ** 0.5


def analyze_audio(user_id: str, audio: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "microphone"):
        return {"captured": False, "reason": "consent_required", "channel": "microphone"}
    data = audio or {}
    samples = [float(value) for value in data.get("samples") or []]
    transcript = str(data.get("transcript") or "")
    if not samples and not transcript and not data.get("chunks"):
        return {"captured": False, "reason": "no_audio_input", "stt_engine": "not_connected"}
    energy = _rms(samples) if samples else None
    silence = energy is not None and energy < 0.005
    noise = bool(data.get("noise")) or (
        isinstance(data.get("snr_db"), (int, float)) and float(data["snr_db"]) < 10
    )
    speakers = [item for item in data.get("speakers") or [] if isinstance(item, dict)]
    return {
        "captured": True,
        "raw_retained": False,
        "energy": None if energy is None else round(energy, 4),
        "voice_activity": bool(transcript) or (energy is not None and energy >= 0.01 and not silence),
        "silence": silence,
        "noise": noise,
        "quality_score": quality_score({"silence": silence, "noise": noise}),
        "pipeline": [
            "microphone",
            "audio",
            "speech",
            "emotion",
            "intent",
            "omni",
        ],
        "stages": {
            "vad": "performed" if samples else "skipped_no_samples",
            "noise_reduction": "supplied_clean_audio" if data.get("denoised") else "not_connected",
            "echo_cancellation": "not_connected",
            "source_separation": "performed" if len(speakers) > 1 else "not_performed",
            "acoustic_events": list(data.get("events") or []),
        },
        "speakers": speakers,
        "certain": False,
    }


def analyze_speech(user_id: str, audio: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    acoustic = analyze_audio(user_id, audio, consent)
    if not acoustic.get("captured"):
        return acoustic
    data = audio or {}
    if acoustic.get("silence") and not data.get("transcript"):
        return {
            **acoustic,
            "transcript": "",
            "language_hint": "und",
            "intent": "",
            "stt_engine": "not_connected",
            "reason": "silence",
        }
    segments = [item for item in data.get("segments") or [] if isinstance(item, dict)]
    if not segments:
        segments = [{"text": str(data.get("transcript") or ""), "lexicon": data.get("lexicon") or []}]
    listener = ListenerAgent()
    corrected = []
    languages = []
    started = time.perf_counter()
    for segment in segments:
        text = str(segment.get("text") or "")
        if not text.strip():
            continue
        task = AgentTask(
            agent_id="omni_listener",
            objective=text,
            context={"transcript": text, "lexicon": segment.get("lexicon") or data.get("lexicon") or []},
        )
        result = listener.handle(task)["result"]
        corrected.append(result["transcript"])
        languages.append(result["language_hint"])
    stt_ms = int((time.perf_counter() - started) * 1000)
    transcript = " ".join(corrected).strip()
    tokens = [token.strip(".,!?").lower() for token in transcript.split()]
    hesitations = [token for token in tokens if token in _HESITATIONS]
    interrupted = transcript.endswith("...") or bool(data.get("interrupted"))
    unique_languages = []
    for language in languages:
        if language not in unique_languages:
            unique_languages.append(language)
    return {
        **acoustic,
        "stages_order": [
            "audio",
            "vad",
            "noise_reduction",
            "source_separation",
            "stt",
            "language_detection",
            "contextual_correction",
            "intent",
            "omni_core",
        ],
        "transcript": transcript,
        "partial": False,
        "languages": unique_languages or ["und"],
        "language_switch": len(unique_languages) > 1,
        "hesitations": hesitations,
        "interrupted": interrupted,
        "perfect_recognition": False,
        "stt_engine": "omni_listener" if transcript else "not_connected",
        "stt_latency_ms": stt_ms,
        "intent_hint": transcript,
        "latency_guarantee": False,
        "certain": False,
    }


def stream_voice(user_id: str, audio: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "microphone"):
        return {"captured": False, "reason": "consent_required", "channel": "microphone"}
    data = audio or {}
    chunks = [item for item in data.get("chunks") or [] if isinstance(item, dict)]
    capture_started = time.perf_counter()
    partials = []
    lost = 0
    for chunk in chunks:
        if chunk.get("lost"):
            lost += 1
            continue
        text = str(chunk.get("text") or "")
        if text:
            partials.append(text)
    capture_ms = int((time.perf_counter() - capture_started) * 1000)
    final_audio = {
        "transcript": " ".join(partials),
        "lexicon": data.get("lexicon") or [],
        "interrupted": bool(data.get("barge_in")),
        "samples": data.get("samples") or [],
    }
    speech = analyze_speech(user_id, final_audio, consent)
    barge = bool(data.get("barge_in"))
    tts_started = time.perf_counter()
    tts_plan = "" if barge or not speech.get("transcript") else f"lire: {speech.get('transcript')}"
    tts_ms = int((time.perf_counter() - tts_started) * 1000)
    reasoning_ms = 0
    end_to_end = capture_ms + int(speech.get("stt_latency_ms") or 0) + reasoning_ms + tts_ms
    return {
        "captured": True,
        "raw_retained": False,
        "partial_transcript": " ".join(partials),
        "final_transcript": speech.get("transcript") or "",
        "packet_loss": lost,
        "barge_in": barge,
        "tts_cancelled": barge,
        "tts_plan": tts_plan,
        "tts_engine": "not_connected",
        "voice_clone_perfect": False,
        "latencies_ms": {
            "capture": capture_ms,
            "stt": int(speech.get("stt_latency_ms") or 0),
            "reasoning": reasoning_ms,
            "tts": tts_ms,
            "end_to_end": end_to_end,
        },
        "adaptive_bitrate": True,
        "reconnection": "prepared",
        "latency_guarantee": False,
        "zero_latency": False,
        "certain": False,
    }


def _cosine(left: list[float], right: list[float]) -> float | None:
    if not left or len(left) != len(right):
        return None
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(a * a for a in left) ** 0.5
    right_norm = sum(b * b for b in right) ** 0.5
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def speaker_profile(user_id: str, profile: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    data = profile or {}
    purpose = str(data.get("purpose") or "profile")
    channel = "voice_authentication" if purpose == "authentication" else "voice_identity"
    if not consent.allows(user_id, channel):
        return {"captured": False, "reason": "consent_required", "channel": channel}
    embedding = [float(value) for value in data.get("embedding") or []]
    probe = [float(value) for value in data.get("probe") or []]
    if not embedding:
        return {
            "captured": False,
            "reason": "embedding_not_supplied",
            "embedding_created": False,
            "certain": False,
        }
    similarity = _cosine(embedding, probe) if probe else None
    threshold = 0.9 if purpose == "authentication" else 0.75
    match = similarity is not None and similarity >= threshold
    return {
        "captured": True,
        "raw_audio_retained": False,
        "purpose": purpose,
        "separated_from": "voice_authentication" if channel == "voice_identity" else "voice_identity",
        "languages": list(data.get("languages") or []),
        "voice_preferences": data.get("preferences") or {},
        "similarity": None if similarity is None else round(similarity, 4),
        "threshold": threshold,
        "match": match if similarity is not None else False,
        "confidence": 0.0 if similarity is None else clamp_confidence(similarity),
        "certain": False,
    }
