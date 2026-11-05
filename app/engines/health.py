"""Honest health of logical engines and physical adapters.

Does not invent connectivity. Azure stays not_connected.
Heavy speech probes stay optional so health checks remain fast.
"""

from __future__ import annotations

from typing import Any

from app.engines import audit_log
from app.engines.connectors import connector_gate
from app.engines.registry import list_engines, run_engine
from app.engines.secrets import secrets_status


def adapter_health(*, light: bool = True) -> dict[str, Any]:
    adapters: dict[str, Any] = {}
    try:
        from app.cognitive_super_core.engines.open_stt import engine_status as vosk_status

        adapters["vosk"] = vosk_status()
    except Exception as exc:  # pragma: no cover
        adapters["vosk"] = {"engine": "vosk", "error": type(exc).__name__, "fr_ready": False}
    try:
        from app.cognitive_super_core.engines.webrtc_media import library_status

        adapters["webrtc"] = library_status()
    except Exception as exc:  # pragma: no cover
        adapters["webrtc"] = {"installed": False, "error": type(exc).__name__, "two_devices": False}
    try:
        from app.cognitive_super_core import local_senses

        if light:
            adapters["speech_sapi"] = {
                "synthesis_connected": None,
                "probed": False,
                "engine": "windows_sapi",
                "opens_microphone": False,
                "note": "light_health_skips_powershell_voice_probe",
            }
        else:
            speech = local_senses.speech_status()
            adapters["speech_sapi"] = {
                "synthesis_connected": bool(speech.get("synthesis_connected")),
                "probed": True,
                "engine": speech.get("engine_synthesis") or "",
                "opens_microphone": False,
            }
        ocr = local_senses.ocr_status()
        adapters["ocr"] = {
            "connected": bool(ocr.get("connected")),
            "reason": ocr.get("reason") or "",
            "executable_present": bool(ocr.get("executable")),
            "probed": True,
        }
        faces = local_senses.face_status()
        objects = local_senses.object_status()
        adapters["vision"] = {
            "yunet": bool(faces.get("connected")),
            "yolox": bool(objects.get("connected")),
            "face_source": faces.get("source") or "",
            "object_reason": objects.get("reason") or "",
        }
    except Exception as exc:  # pragma: no cover
        adapters["speech_sapi"] = {"synthesis_connected": False, "probed": False, "error": type(exc).__name__}
        adapters["ocr"] = {"connected": False, "reason": type(exc).__name__}
        adapters["vision"] = {"yunet": False, "yolox": False}
    return adapters


def logical_engine_health() -> list[dict[str, Any]]:
    rows = []
    for item in list_engines():
        engine_id = item["engine_id"]
        probe = run_engine(engine_id, {})
        result = probe.get("result") if isinstance(probe.get("result"), dict) else {}
        status = str(probe.get("status") or "")
        connected = status not in {"NOT_CONNECTED", "FAILED"} and result.get("connected", True) is not False
        if status == "NOT_CONNECTED" or result.get("connected") is False:
            connected = False
        rows.append({
            "group": item["group"],
            "engine_id": engine_id,
            "status": status,
            "connected": connected,
            "azure_used": False,
            "external_execution": False,
        })
    return rows


def health_report(*, light: bool = True) -> dict[str, Any]:
    logical = logical_engine_health()
    adapters = adapter_health(light=light)
    secrets = secrets_status()
    gate = connector_gate().health()
    report = {
        "system": "omni-engines",
        "logical_engines": len(logical),
        "logical": logical,
        "adapters": adapters,
        "connectors": gate,
        "secrets": secrets,
        "azure_used": False,
        "external_execution": False,
        "second_orchestrator": False,
        "second_memory": False,
        "second_cycle": False,
        "light": light,
    }
    audit_log.record("health_report", detail={"logical_engines": len(logical), "azure_used": False, "light": light})
    return report
