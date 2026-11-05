"""Local work for the personal intelligences that only had an empty dossier.

Each function uses values the caller already supplied. None listens to a
microphone, writes audio, builds a mesh, executes code, or issues a secret.
"""

from __future__ import annotations

import ast
from time import perf_counter_ns
from typing import Any

from app.personal_assistant.assistant import split_commands

_SLANG = {
    "jsuis": "je suis",
    "chuis": "je suis",
    "jve": "je vais",
    "bjr": "bonjour",
    "mdr": "rire",
}
_IDIOMS = {
    "it's raining cats and dogs": "il pleut très fort",
    "il pleut des cordes": "il pleut très fort",
}
_GLOSS = {"bonjour": "hello", "merci": "thank you", "hello": "bonjour"}
_WAKE = ("hey omni", "ok omni", "omni")
_GESTURES = {"bonjour": "wave", "merci": "nod", "stop": "palm"}
_TONES = {"joyeux": "smile", "triste": "sad", "colere": "frown", "calme": "neutral"}
_VOICES = {"joyeux", "chuchote", "autoritaire", "rassurant"}
_DIALECTS = {"fr-fr", "fr-ca", "fr-af", "en-us", "en-gb"}
_STYLES = {"realistic", "cartoon"}
_PHONEME = {"a": 0.2, "o": 0.1, "i": -0.1}
_UNITS = {("km", "m"): 1000.0, ("m", "km"): 0.001, ("kg", "g"): 1000.0, ("g", "kg"): 0.001, ("h", "min"): 60.0, ("min", "h"): 1 / 60}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _numbers(value: Any) -> list[float]:
    if not isinstance(value, list):
        return []
    return [float(item) for item in value if _number(item)]


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def wake_word(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    return _done({"detected": any(token in text for token in _WAKE), "listening": False})


def acoustic_cleaner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    if len(samples) < 3:
        return _done({"kept": samples, "removed": 0, "audio_written": False})
    ordered = sorted(abs(item) for item in samples)
    limit = ordered[len(ordered) // 2] * 3 or 1.0
    kept = [item for item in samples if abs(item) <= limit]
    return _done({"kept": kept, "removed": len(samples) - len(kept), "audio_written": False})


def phonetic_decoder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    words = str(payload.get("text") or "").split()
    changed = False
    decoded = []
    for word in words:
        replacement = _SLANG.get(word.lower())
        decoded.append(replacement or word)
        changed = changed or replacement is not None
    return _done({"text": " ".join(decoded), "decoded": changed})


def prosody_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    volume = payload.get("volume")
    rate = payload.get("rate")
    if not _number(volume) and not _number(rate):
        return _done({"measured": False})
    labels = []
    if _number(volume) and float(volume) >= 0.8:
        labels.append("loud")
    if _number(rate) and float(rate) >= 1.2:
        labels.append("fast")
    return _done({"labels": labels, "measured": True, "audio_read": False})


def speech_to_text(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        return _done({"transcript_produced": False, "latency_guarantee": False})
    return _done({"text": transcript.strip(), "transcript_produced": True, "latency_guarantee": False})


def contextual_filler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    screen = payload.get("screen") if isinstance(payload.get("screen"), str) else ""
    resolved = False
    if screen:
        for pronoun in ("ça", "cela", "ca"):
            if pronoun in text:
                text = text.replace(pronoun, screen, 1)
                resolved = True
                break
    return _done({"text": text, "resolved": resolved, "speech_invented": False})


def voice_latency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    delays = _numbers(payload.get("delays_ms"))
    if not delays:
        return _done({"chosen_ms": None, "latency_guaranteed": False})
    return _done({"chosen_ms": min(delays), "latency_guaranteed": False})


def mesh_deformation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points = payload.get("points")
    phoneme = str(payload.get("phoneme") or "")
    if not isinstance(points, list) or phoneme not in _PHONEME:
        return _done({"adjusted": False, "mesh_generated": False})
    shift = _PHONEME[phoneme]
    adjusted = []
    for point in points:
        if not isinstance(point, list) or len(point) < 3 or not all(_number(axis) for axis in point[:3]):
            return _done({"adjusted": False, "mesh_generated": False})
        adjusted.append([float(point[0]) + shift, float(point[1]), float(point[2])])
    return _done({"points": adjusted, "adjusted": True, "mesh_generated": False})


def emotion_syncer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "").lower()
    return _done({"expression": _TONES.get(tone, "neutral"), "generated": False})


def micro_expression(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interval = payload.get("interval_ms")
    if not _number(interval) or float(interval) <= 0:
        return _done({"blinks": [], "frames_rendered": False})
    step = float(interval)
    blinks = [step * index for index in range(1, int(1000 / step) + 1)]
    return _done({"blinks_ms": blinks, "frames_rendered": False})


def style_swapper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    style = str(payload.get("style") or "")
    return _done({"style": style if style in _STYLES else "", "accepted": style in _STYLES, "generated": False})


def dynamic_lighting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    brightness = payload.get("brightness")
    if not _number(brightness):
        return _done({"level": "", "rendered": False})
    value = float(brightness)
    level = "low" if value < 0.3 else "high" if value > 0.7 else "mid"
    return _done({"level": level, "rendered": False})


def physics_step(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    position = payload.get("position")
    velocity = payload.get("velocity")
    dt = payload.get("dt")
    if not all(_number(item) for item in (position, velocity, dt)):
        return _done({"step_computed": False, "simulated": False})
    return _done({"next": float(position) + float(velocity) * float(dt), "step_computed": True, "simulated": False})


def gesture_binder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    gesture = next((name for token, name in _GESTURES.items() if token in text), "")
    return _done({"gesture": gesture, "bound": bool(gesture), "animation_played": False})


def texture_streamer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    budget = payload.get("budget")
    sizes = _numbers(payload.get("sizes"))
    cap = float(budget) if _number(budget) and float(budget) > 0 else 0.0
    return _done({"selected": [item for item in sizes if item <= cap], "streamed": False})


def eye_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    horizontal = payload.get("x")
    vertical = payload.get("y")
    if not _number(horizontal) or not _number(vertical):
        return _done({"look_at": [], "tracked": False})
    return _done({"look_at": [float(horizontal), float(vertical)], "tracked": False})


def frame_rate_locker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    fps = payload.get("fps")
    accepted = isinstance(fps, int) and not isinstance(fps, bool) and fps in {60, 120}
    return _done({"accepted": accepted, "target_fps": fps if accepted else None, "applied": False, "locked": False})


def algorithmic_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    numbers = _numbers(payload.get("numbers"))
    return _done({"numbers": sorted(numbers), "optimized": bool(numbers), "funet_modified": False})


def graph_plotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points = payload.get("points")
    if not isinstance(points, list) or not points:
        return _done({"bounds": {}, "image_written": False})
    pairs = []
    for point in points:
        if not isinstance(point, list) or len(point) < 2 or not _number(point[0]) or not _number(point[1]):
            return _done({"bounds": {}, "image_written": False})
        pairs.append((float(point[0]), float(point[1])))
    return _done(
        {
            "bounds": {
                "min_x": min(item[0] for item in pairs),
                "max_x": max(item[0] for item in pairs),
                "min_y": min(item[1] for item in pairs),
                "max_y": max(item[1] for item in pairs),
            },
            "image_written": False,
        }
    )


def performance_benchmarker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    count = payload.get("iterations")
    steps = count if isinstance(count, int) and not isinstance(count, bool) and 0 < count <= 10000 else 1000
    started = perf_counter_ns()
    total = 0
    for index in range(steps):
        total += index
    elapsed = perf_counter_ns() - started
    return _done({"elapsed_ns": elapsed, "iterations": steps, "checksum": total, "benchmarked": True})


def memory_allocator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    budget = payload.get("budget")
    remaining = float(budget) if _number(budget) and float(budget) >= 0 else 0.0
    plan = []
    for item in payload.get("requests") or []:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not _number(item.get("bytes")):
            continue
        size = float(item["bytes"])
        if size <= remaining:
            remaining -= size
            plan.append(item["name"])
    return _done({"plan": plan, "remaining": remaining, "allocated": False, "os_changed": False})


def parallel_threader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = _strings(payload.get("items"))
    width = payload.get("width")
    cap = width if isinstance(width, int) and not isinstance(width, bool) and width > 0 else 2
    chunks = [items[index : index + cap] for index in range(0, len(items), cap)]
    return _done({"chunks": chunks, "threads_started": False})


def predictive_analytics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    numbers = _numbers(payload.get("numbers"))
    if len(numbers) < 2:
        return _done({"next": None, "predicted": False, "hardware_read": False})
    delta = sum(numbers[index] - numbers[index - 1] for index in range(1, len(numbers))) / (len(numbers) - 1)
    return _done({"next": numbers[-1] + delta, "predicted": True, "hardware_read": False})


def mood_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    if any(token in text for token in ("merci", "content", "super")):
        label = "positive"
    elif any(token in text for token in ("nul", "triste", "fache")):
        label = "negative"
    elif text:
        label = "neutral"
    else:
        return _done({"label": "", "detected": False, "sensor_read": False})
    return _done({"label": label, "detected": True, "sensor_read": False})


def profile_synchronizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    keys = [key for key in preferences if isinstance(key, str)]
    return _done({"updated": keys, "synced": False, "interface_blocked": False})


def logic_prototyper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = split_commands(str(payload.get("text") or ""))
    return _done({"steps": steps, "prototype_written": False, "executed": False})


def bug_hunter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str) or len(source) > 4000:
        return "BLOCKED", {"executed": False, "filesystem_scanned": False}
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return _done({"findings": ["syntax"], "executed": False, "filesystem_scanned": False})
    findings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            findings.append("constant_true_loop")
    return _done({"findings": findings, "executed": False, "filesystem_scanned": False})


def code_formatter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str):
        return _done({"formatted": False, "executed": False})
    cleaned = "\n".join(line.rstrip() for line in source.splitlines())
    return _done({"source": cleaned, "formatted": cleaned != source or bool(source), "executed": False})


def api_binder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    endpoint = payload.get("endpoint") if isinstance(payload.get("endpoint"), str) else ""
    known = set(_strings(payload.get("endpoints")))
    return _done({"bound": endpoint in known and bool(endpoint), "called": False})


def dependency_resolver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    required = _strings(payload.get("required"))
    available = set(_strings(payload.get("available")))
    return _done({"missing": [item for item in required if item not in available], "installed": False})


def refactoring_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source") if isinstance(payload.get("source"), str) else ""
    seen: set[str] = set()
    duplicates = []
    for line in source.splitlines():
        cleaned = line.strip()
        if cleaned and cleaned in seen:
            duplicates.append(cleaned)
        seen.add(cleaned)
    return _done({"duplicates": duplicates, "refactored": False, "executed": False})


def activity_sensor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status = str(payload.get("status") or "").lower()
    labels = {"busy": "busy", "occupe": "busy", "telephone": "phone", "phone": "phone", "available": "available"}
    state = labels.get(status, "")
    return _done({"state": state, "sensed": bool(state), "sensor_read": False})


def audio_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").strip()
    return _done({"script": text, "spoken": False, "audio_written": False})


def visual_displayer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    title = str(payload.get("title") or "").strip()
    return _done({"capsule": title, "displayed": False})


def read_status_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    read = bool(payload.get("read"))
    terminals = [{"name": name, "read": read} for name in _strings(payload.get("terminals"))]
    return _done({"read": read, "terminals": terminals, "synced_external": False})


def feedback_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rejected = bool(payload.get("rejected"))
    return _done({"rule": "raise_threshold" if rejected else "keep", "learned": False})


def biometric_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"access_granted": False, "samples_taken": False, "reason": "no_biometric_sensor"})


def packet_inspector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rate = payload.get("rate")
    threshold = payload.get("threshold")
    limit = float(threshold) if _number(threshold) and float(threshold) >= 0 else 1000.0
    flagged = _number(rate) and float(rate) > limit
    return _done({"flagged": flagged, "captured": False})


def memory_shield(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.cognitive_super_core.cognition import scrub_text

    return _done({"text": scrub_text(str(payload.get("text") or "")), "encrypted": False, "ram_protected": False})


def malware_scanner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = payload.get("name") if isinstance(payload.get("name"), str) else ""
    blocklist = set(_strings(payload.get("blocklist")))
    return _done({"matched": name in blocklist and bool(name), "filesystem_scanned": False, "scanned": False})


def anomalous_behavior(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    values = _numbers(payload.get("values"))
    if len(values) < 3:
        return _done({"detected": False, "system_inspected": False})
    ordered = sorted(values)
    median = ordered[len(ordered) // 2]
    outliers = [item for item in values if abs(item - median) > max(1.0, abs(median))]
    return _done({"outliers": outliers, "detected": bool(outliers), "system_inspected": False})


def quantum_encrypter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"operational": True, "encrypted": False, "quantum_hardware": False, "ciphertext": None})


def access_token_renewer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    expires = payload.get("expires_at_ms")
    now = payload.get("now_ms")
    due = _number(expires) and _number(now) and float(expires) <= float(now)
    return _done({"renewal_due": due, "token_issued": False})


def device_fingerprinter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    integrity = payload.get("integrity_ok")
    return _done(
        {
            "mismatch": integrity is False,
            "fingerprinted": False,
            "hardware_read": False,
        }
    )


def idiom_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    lowered = text.lower()
    for source, target in _IDIOMS.items():
        if source in lowered:
            return _done({"text": target, "translated": True, "model_used": False})
    return _done({"text": text, "translated": False, "model_used": False})


def audio_stream_aligner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    video = payload.get("video_ms")
    audio = payload.get("audio_ms")
    if not _number(video) or not _number(audio):
        return _done({"offset_ms": None, "aligned": False, "audio_written": False})
    return _done({"offset_ms": float(video) - float(audio), "aligned": True, "audio_written": False})


def text_overlay_painter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    for source, target in glossary.items():
        if isinstance(source, str) and isinstance(target, str):
            text = text.replace(source, target)
    return _done({"text": text, "painted": False})


def slang_decoder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return phonetic_decoder(payload)


def dialect_matcher(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    dialect = str(payload.get("dialect") or "")
    return _done({"dialect": dialect if dialect in _DIALECTS else "", "matched": dialect in _DIALECTS, "model_used": False})


def subtitle_injector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    words = str(payload.get("text") or "").split()
    duration = payload.get("duration_ms")
    step = float(duration) / len(words) if _number(duration) and float(duration) > 0 and words else 0.0
    cues = [{"word": word, "at_ms": step * index} for index, word in enumerate(words)]
    return _done({"cues": cues, "burned_in": False, "live": False})


def offline_model_loader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    word = str(payload.get("word") or "").lower()
    gloss = _GLOSS.get(word, "")
    return _done({"gloss": gloss, "found": bool(gloss), "model_loaded": False})


def latency_compandor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    durations = _numbers(payload.get("durations_ms"))
    budget = payload.get("budget_ms")
    cap = float(budget) if _number(budget) and float(budget) >= 0 else 0.0
    total = sum(durations)
    return _done({"total_ms": total, "within_budget": total <= cap, "guaranteed": False})


def acoustic_sampler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    features = payload.get("features") if isinstance(payload.get("features"), dict) else {}
    kept = {key: value for key, value in features.items() if isinstance(key, str) and _number(value)}
    return _done({"features": kept, "samples_retained": False})


def pitch_matcher(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = payload.get("target")
    actual = payload.get("actual")
    tolerance = payload.get("tolerance")
    limit = float(tolerance) if _number(tolerance) and float(tolerance) >= 0 else 5.0
    if not _number(target) or not _number(actual):
        return _done({"matched": False, "audio_written": False})
    return _done({"difference": abs(float(target) - float(actual)), "matched": abs(float(target) - float(actual)) <= limit, "audio_written": False})


def breathing_simulator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    sentences = [part.strip() for part in str(payload.get("text") or "").split(".") if part.strip()]
    return _done({"pauses": max(0, len(sentences) - 1), "audio_written": False})


def tonal_shifter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    intent = str(payload.get("intent") or "")
    return _done({"intent": intent if intent in _VOICES else "", "accepted": intent in _VOICES, "audio_written": False})


def speed_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rate = payload.get("rate")
    accepted = _number(rate) and 0.5 <= float(rate) <= 2
    return _done({"accepted": accepted, "rate": float(rate) if accepted else None, "audio_written": False})


def artefact_cleaner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return acoustic_cleaner(payload)


def phoneme_library(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    word = str(payload.get("word") or "")
    grid = [letter for letter in word.lower() if letter.isalpha()]
    return _done({"grid": grid, "library_written": False, "complete": False})


def multi_language_vectorizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    voice = payload.get("voice_id") if isinstance(payload.get("voice_id"), str) else ""
    language = payload.get("language") if isinstance(payload.get("language"), str) else ""
    return _done({"voice_id": voice, "language": language, "identity_kept": bool(voice and language), "vectors_written": False})


def voice_storage_encrypter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"stored": False, "encrypted": False, "samples_retained": False})


def streaming_wave_formatter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    packets = payload.get("packets") if isinstance(payload.get("packets"), list) else []
    return _done({"packets": len(packets), "audio_written": False, "voice_clone_perfect": False, "bytes_written": False})


def search_history_weaver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    query = {token.lower() for token in str(payload.get("text") or "").split() if len(token) > 3}
    related = []
    for item in _strings(payload.get("history")):
        if query and query.intersection(item.lower().split()):
            related.append(item)
    return _done({"related": related, "history_collected": False})


def preference_follower(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    action = str(payload.get("action") or "").lower()
    forbidden = [item.lower() for item in _strings(payload.get("charter"))]
    blocked = [item for item in forbidden if item and item in action]
    return _done({"allowed": not blocked, "blocked_by": blocked, "executed": False, "learned": False})


def error_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    alternatives = _strings(payload.get("alternatives"))
    return _done({"error": str(payload.get("error") or ""), "alternative": alternatives[0] if alternatives else "", "retried": False})


def task_chainer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = _strings(payload.get("steps"))
    sensitive = any(token in step.lower() for step in steps for token in ("publie", "envoie", "paie", "supprime"))
    return _done({"order": steps, "needs_confirmation": sensitive, "executed": False})


def confirmation_decider(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or payload.get("action") or "").lower()
    sensitive = bool(payload.get("sensitive")) or any(token in text for token in ("publie", "envoie", "paie", "supprime"))
    if sensitive and not payload.get("confirmed"):
        return "BLOCKED", {"executed": False, "needs_confirmation": True, "reason": "confirmation_required"}
    return _done({"executed": False, "needs_confirmation": sensitive, "confirmed": bool(payload.get("confirmed"))})


def intent_extractor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    commands = split_commands(text)
    lowered = text.lower()
    if any(token in lowered for token in ("publie", "envoie", "paie", "supprime")):
        kind = "sensitive_action"
    elif "prépare" in lowered or "prepare" in lowered:
        kind = "plan"
    elif commands:
        kind = "command"
    else:
        kind = "unknown"
    return _done({"intent": kind, "command": commands[0] if commands else "", "authorized_action": False})


def matrix_cruncher(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    if not isinstance(left, list) or not isinstance(right, list) or not left or not right:
        return _done({"computed": False, "value": None})
    if not all(isinstance(row, list) and row for row in left + right):
        return _done({"computed": False, "value": None})
    width = len(left[0])
    if any(len(row) != width for row in left) or len(right) != width:
        return _done({"computed": False, "value": None})
    columns = len(right[0])
    if any(len(row) != columns for row in right):
        return _done({"computed": False, "value": None})
    try:
        value = [
            [sum(float(left[row][shared]) * float(right[shared][col]) for shared in range(width)) for col in range(columns)]
            for row in range(len(left))
        ]
    except (TypeError, ValueError):
        return _done({"computed": False, "value": None})
    return _done({"computed": True, "operation": "multiply", "value": value})


def numeric_formatter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    number = payload.get("number")
    if isinstance(number, bool) or not _number(number):
        return _done({"formatted": False})
    source = payload.get("unit_from") if isinstance(payload.get("unit_from"), str) else ""
    target = payload.get("unit_to") if isinstance(payload.get("unit_to"), str) else ""
    factor = _UNITS.get((source, target))
    if factor is not None:
        return _done({"formatted": True, "text": str(float(number) * factor), "unit": target})
    places = payload.get("places")
    if isinstance(places, int) and not isinstance(places, bool) and 0 <= places <= 6:
        return _done({"formatted": True, "text": f"{float(number):.{places}f}"})
    return _done({"formatted": True, "text": str(number)})


def notification_grader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.personal_assistant.assistant import notification_priority

    priority = notification_priority(str(payload.get("title") or ""), str(payload.get("message") or ""))
    score = {"high": 90, "normal": 50, "low": 20}[priority]
    return _done({"priority": priority, "score": score, "sent": False})


def syntax_validator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str) or len(source) > 4000:
        return "BLOCKED", {"executed": False, "reason": "source_rejected"}
    language = str(payload.get("language") or "python").lower()
    if language == "dart":
        pairs = {"}": "{", ")": "(", "]": "["}
        stack: list[str] = []
        for character in source:
            if character in "{[(":
                stack.append(character)
            elif character in ")]}":
                if not stack or stack.pop() != pairs[character]:
                    return _done({"valid": False, "language": "dart", "executed": False})
        return _done({"valid": not stack, "language": "dart", "executed": False})
    try:
        ast.parse(source)
    except SyntaxError as exc:
        return _done({"valid": False, "error": exc.msg, "language": "python", "executed": False})
    return _done({"valid": True, "language": "python", "executed": False})
