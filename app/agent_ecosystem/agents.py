"""Fifteen specialized OMNI agents.

Each agent prepares a bounded result from the data it is given.
None of them claims a measurement it did not receive.
"""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.runtime import AgentTask, SpecializedAgent, ToolPolicy
from app.cognitive_super_core.contracts import clamp_confidence


def _memory_notes(task: AgentTask) -> list[str]:
    notes = []
    for item in task.available_memory:
        if isinstance(item, dict) and item.get("content") and not item.get("sensitive"):
            notes.append(str(item["content"])[:180])
    return notes[:5]


def _distance(left: str, right: str) -> int:
    if left == right:
        return 0
    previous = list(range(len(right) + 1))
    for i, left_char in enumerate(left, start=1):
        current = [i]
        for j, right_char in enumerate(right, start=1):
            insert = current[j - 1] + 1
            delete = previous[j] + 1
            replace = previous[j - 1] + (left_char != right_char)
            current.append(min(insert, delete, replace))
        previous = current
    return previous[-1]


class ListenerAgent(SpecializedAgent):
    agent_id = "omni_listener"
    name = "OMNI LISTENER"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(
            allowed=["speech_to_text"],
            optional=["memory_read"],
            forbidden=["external_send", "web_search", "payment"],
        )

    def handle(self, task: AgentTask) -> dict[str, Any]:
        raw = str(task.context.get("transcript") or task.objective)
        lexicon = [str(word).lower() for word in task.context.get("lexicon") or []]
        corrected = []
        for token in raw.split():
            key = token.lower()
            match = min(lexicon, key=lambda word: _distance(key, word)) if lexicon else ""
            if match and _distance(key, match) <= 2:
                corrected.append(match)
            else:
                corrected.append(token)
        text = " ".join(corrected)
        language = _language_hint(text)
        return {
            "result": {
                "transcript": text,
                "language_hint": language,
                "multilingual_ready": True,
                "perfect_recognition": False,
            },
            "confidence": clamp_confidence(0.62 if lexicon else 0.45),
            "evidence": [f"input_length={len(raw)}", f"language_hint={language}"],
            "tool_usage": ["speech_to_text"],
            "side_effects": [],
        }


class EmotionAgent(SpecializedAgent):
    agent_id = "omni_emotion"
    name = "OMNI EMOTION"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["emotion_signal"], optional=["memory_read"], forbidden=["medical_diagnosis", "external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        signals = task.context.get("signals") or {}
        if not signals and not task.objective.strip():
            confidence = 0.0
        else:
            confidence = 0.4 if signals else 0.25
        label = "insufficient_signal"
        if isinstance(signals, dict) and signals.get("text_cue"):
            label = str(signals["text_cue"])
            confidence = 0.55
        return {
            "result": {
                "signal": label,
                "confidence": clamp_confidence(confidence),
                "uncertainty": round(1 - clamp_confidence(confidence), 4),
                "medical_diagnosis": False,
                "vital_signals": "not_connected",
            },
            "confidence": confidence,
            "evidence": ["estimation_only"] + ([f"cues={list(signals)}"] if isinstance(signals, dict) else []),
            "tool_usage": ["emotion_signal"] if signals else [],
            "recommendations": ["Do not treat this estimate as a medical conclusion."],
            "side_effects": [],
        }


class ExplorerAgent(SpecializedAgent):
    agent_id = "omni_explorer"
    name = "OMNI EXPLORER"

    def __init__(self, searcher: Any | None = None) -> None:
        super().__init__()
        self._searcher = searcher
        self.tools = ToolPolicy(allowed=["web_search"], optional=["memory_read"], forbidden=["external_send", "payment"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        if self._searcher is None:
            return {
                "result": {"sources": [], "consulted": False, "synthesis": "Aucune source consultée."},
                "confidence": 0.2,
                "evidence": ["search_backend_not_called"],
                "errors": ["search_not_performed"],
                "side_effects": [],
            }
        found = list(self._searcher(task.objective) or [])
        return {
            "result": {
                "sources": found,
                "consulted": True,
                "synthesis": f"{len(found)} source(s) retournée(s) par le moteur de recherche.",
            },
            "confidence": 0.7 if found else 0.35,
            "evidence": [item.get("url", "no-url") for item in found if isinstance(item, dict)],
            "tool_usage": ["web_search"],
            "side_effects": [],
        }


class GhostwriterAgent(SpecializedAgent):
    agent_id = "omni_ghostwriter"
    name = "OMNI GHOSTWRITER"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(
            allowed=["draft_text"],
            optional=["memory_read"],
            forbidden=["external_send"],
        )

    def permission_block(self, task: AgentTask) -> str:
        mode = str(task.context.get("mode") or "suggestion")
        if mode == "delegate" and "SENSITIVE_EXECUTE" not in task.permissions:
            return "delegate_requires_sensitive_permission"
        return super().permission_block(task)

    def handle(self, task: AgentTask) -> dict[str, Any]:
        mode = str(task.context.get("mode") or "suggestion")
        style = task.context.get("style") or {}
        tone = style.get("tone") if isinstance(style, dict) else "neutre"
        draft = f"{task.objective}".strip()
        sent = mode == "delegate" and "SENSITIVE_EXECUTE" in task.permissions
        return {
            "result": {
                "mode": mode,
                "draft": draft,
                "tone": tone or "neutre",
                "sent": sent,
                "writing_copilot": "not_connected",
            },
            "confidence": 0.6,
            "evidence": _memory_notes(task) or ["no_style_memory"],
            "side_effects": ["message_sent"] if sent else [],
            "tool_usage": ["draft_text"],
        }


class VoiceAgent(SpecializedAgent):
    agent_id = "omni_voice"
    name = "OMNI VOICE"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["text_to_speech"], optional=["memory_read"], forbidden=["external_send"])

    def permission_block(self, task: AgentTask) -> str:
        if task.context.get("clone") and not task.context.get("voice_consent"):
            return "voice_consent_required"
        return super().permission_block(task)

    def handle(self, task: AgentTask) -> dict[str, Any]:
        return {
            "result": {
                "speech_plan": task.objective,
                "language_hint": _language_hint(task.objective),
                "voice_clone_perfect": False,
                "consent": bool(task.context.get("voice_consent")),
                "prosody": task.context.get("prosody") or "neutral",
            },
            "confidence": 0.5,
            "evidence": ["tts_plan_only"],
            "tool_usage": ["text_to_speech"],
            "side_effects": [],
        }


class ForgeAgent(SpecializedAgent):
    agent_id = "omni_3d_forge"
    name = "OMNI 3D FORGE"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["asset_plan"], optional=[], forbidden=["external_send", "web_search"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        stages = ["capture", "photogrammetry", "nerf_or_gaussian_splatting", "rigging", "expression", "animation", "export", "compression"]
        return {
            "result": {"job": task.objective, "stages": stages, "mesh_generated": False},
            "confidence": 0.45,
            "artifacts": [{"kind": "pipeline", "stages": stages}],
            "evidence": ["no_geometry_rendered"],
            "tool_usage": ["asset_plan"],
            "side_effects": [],
        }


class CopilotAgent(SpecializedAgent):
    agent_id = "omni_copilot"
    name = "OMNI COPILOT"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["ui_guidance"], optional=[], forbidden=["external_send", "unattended_click"])

    def permission_block(self, task: AgentTask) -> str:
        if task.context.get("click") and "SENSITIVE_EXECUTE" not in task.permissions:
            return "click_not_authorized"
        return super().permission_block(task)

    def handle(self, task: AgentTask) -> dict[str, Any]:
        elements = list(task.context.get("elements") or [])
        steps = [f"Repérer {element}" for element in elements] or ["Décrire l'écran avant toute action."]
        return {
            "result": {"steps": steps, "clicked": False},
            "confidence": 0.55 if elements else 0.3,
            "evidence": [f"elements={len(elements)}"],
            "tool_usage": ["ui_guidance"],
            "side_effects": [],
        }


class DirectorAgent(SpecializedAgent):
    agent_id = "omni_director"
    name = "OMNI DIRECTOR"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["media_plan"], optional=["vfx_event"], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        return {
            "result": {
                "scene": task.objective,
                "events": [{"type": "scene_ready", "target": "omni_vfx"}],
                "quality_metrics": {
                    "resolution_target": task.context.get("resolution") or "unspecified",
                    "identity_consistency": "not_measured",
                    "photorealism_guaranteed": False,
                },
                "real_video_engine": "not_connected",
            },
            "confidence": 0.4,
            "evidence": ["plan_only"],
            "tool_usage": ["media_plan"],
            "side_effects": [],
        }


class MediatorAgent(SpecializedAgent):
    agent_id = "omni_mediator"
    name = "OMNI MEDIATOR"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["conversation_summary"], optional=[], forbidden=["external_send", "punish_user"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        views = list(task.context.get("perspectives") or [])
        text = " ".join(views).lower() + " " + task.objective.lower()
        harassment = any(token in text for token in ("insulte", "harcèle", "harcele", "menace"))
        return {
            "result": {
                "perspectives": views,
                "agreement": len(views) <= 1,
                "uncertainty": "Les intentions des personnes ne sont pas établies.",
                "absolute_judge": False,
                "harassment_risk": harassment,
                "spoiler_risk": "spoiler" in text,
            },
            "confidence": 0.5 if views else 0.3,
            "evidence": [f"perspectives={len(views)}"],
            "tool_usage": ["conversation_summary"],
            "side_effects": [],
        }


class ExecutorAgent(SpecializedAgent):
    agent_id = "omni_executor"
    name = "OMNI EXECUTOR"

    def __init__(self) -> None:
        super().__init__()
        self.required_permission = "PREPARE"
        self.tools = ToolPolicy(
            allowed=["authorized_action"],
            optional=[],
            forbidden=["web_search", "unattended_payment"],
        )

    def permission_block(self, task: AgentTask) -> str:
        if task.sensitive and "SENSITIVE_EXECUTE" not in task.permissions:
            return "sensitive_permission_required"
        return ""

    def handle(self, task: AgentTask) -> dict[str, Any]:
        executed = "SENSITIVE_EXECUTE" in task.permissions and task.sensitive
        return {
            "result": {
                "plan": ["permission", "action", "result", "verification"],
                "executed": executed,
                "action": task.objective,
            },
            "confidence": 0.66 if executed else 0.5,
            "evidence": ["control_gate"],
            "side_effects": ["external_action"] if executed else [],
            "tool_usage": ["authorized_action"] if executed else [],
        }


class EcoAgent(SpecializedAgent):
    agent_id = "omni_eco"
    name = "OMNI ECO"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["resource_profile"], optional=[], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        battery = task.context.get("battery_percent")
        economy = isinstance(battery, (int, float)) and battery < 20
        return {
            "result": {
                "economy_mode": economy,
                "placement": "edge" if economy else "cloud_or_edge",
                "quantum_calc": "delegate_only",
                "battery_percent": battery,
            },
            "confidence": 0.7 if battery is not None else 0.3,
            "evidence": ["battery_signal"] if battery is not None else ["battery_missing"],
            "tool_usage": ["resource_profile"],
            "side_effects": [],
        }


class MaestroAgent(SpecializedAgent):
    agent_id = "omni_maestro"
    name = "OMNI MAESTRO"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["studio_plan"], optional=[], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        stages = ["SCRIPT", "STORYBOARD", "ASSETS", "AUDIO", "ANIMATION", "RENDER", "REVIEW", "FINAL"]
        return {
            "result": {"title": task.objective, "stages": stages, "rendered": False, "lip_sync": "planned"},
            "confidence": 0.45,
            "artifacts": [{"kind": "studio_pipeline", "stages": stages}],
            "tool_usage": ["studio_plan"],
            "side_effects": [],
        }


class VfxAgent(SpecializedAgent):
    agent_id = "omni_vfx"
    name = "OMNI VFX"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["effect_plan"], optional=["director_event"], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        events = list(task.context.get("director_events") or [])
        return {
            "result": {
                "effects": ["light", "particles"] if events else [],
                "accepted_events": len(events),
                "rendered": False,
            },
            "confidence": 0.5 if events else 0.35,
            "evidence": [f"director_events={len(events)}"],
            "tool_usage": ["effect_plan"],
            "side_effects": [],
        }


class EdgeAgent(SpecializedAgent):
    agent_id = "omni_edge"
    name = "OMNI EDGE"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["placement"], optional=[], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        online = bool(task.context.get("online", True))
        return {
            "result": {
                "placement": "edge_offline" if not online else "edge_or_cloud",
                "quantum_hardware": False,
                "encryption": "required_for_transfer",
                "fallback": "offline" if not online else "cloud",
            },
            "confidence": 0.6,
            "evidence": [f"online={online}"],
            "tool_usage": ["placement"],
            "side_effects": [],
        }


class StreamAgent(SpecializedAgent):
    agent_id = "omni_stream"
    name = "OMNI STREAM"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["stream_plan"], optional=[], forbidden=["external_send"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        bandwidth = task.context.get("bandwidth_kbps")
        bitrate = 800 if isinstance(bandwidth, (int, float)) and bandwidth < 1500 else 2500
        return {
            "result": {
                "adaptive_bitrate_kbps": bitrate,
                "predictive_buffering": True,
                "packet_reconstruction": "planned",
                "language_routing": _language_hint(task.objective),
                "latency_guarantee": False,
            },
            "confidence": 0.5 if bandwidth is not None else 0.3,
            "evidence": ["no_universal_latency_promise"],
            "tool_usage": ["stream_plan"],
            "side_effects": [],
        }


def _language_hint(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("bonjour", "prépare", "prepare", "réunion")):
        return "fr"
    if any(token in lowered for token in ("hello", "meeting", "please")):
        return "en"
    if any(token in lowered for token in ("hola", "reunión")):
        return "es"
    return "und"


def build_specialized_agents(searcher: Any | None = None) -> dict[str, SpecializedAgent]:
    agents: list[SpecializedAgent] = [
        ListenerAgent(),
        EmotionAgent(),
        ExplorerAgent(searcher),
        GhostwriterAgent(),
        VoiceAgent(),
        ForgeAgent(),
        CopilotAgent(),
        DirectorAgent(),
        MediatorAgent(),
        ExecutorAgent(),
        EcoAgent(),
        MaestroAgent(),
        VfxAgent(),
        EdgeAgent(),
        StreamAgent(),
    ]
    return {agent.agent_id: agent for agent in agents}
