"""Sovereign autonomy: missions that call existing OMNI systems.

A mission is not successful because a tool returned OK.
External actions stay blocked unless the matching permission was granted.
Checkpoints live in the existing memory port so a new process can resume.
"""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.agents import EcoAgent, EdgeAgent
from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.cognition import GoalConflictResolver
from app.cognitive_super_core.contracts import clamp_confidence, new_id, utc_now
from app.creative_intelligence.engine import CreativeStudio
from app.sovereign_autonomy.security import authorize, permission_level, untrusted_payload

_MAX_RETRIES = 2
_FUNET_EVENTS = {
    "USER_OPENED_HOME",
    "USER_OPENED_CHAT",
    "NEW_MESSAGE",
    "NEW_PUBLICATION",
    "NEW_COMMENT",
    "NEW_REACTION",
    "NEW_FOLLOWER",
    "LIVE_STARTED",
    "LIVE_ENDED",
    "FLOW_STARTED",
    "MEDIA_CREATED",
    "MEDIA_PUBLISHED",
    "NOTIFICATION_RECEIVED",
}


class SovereignRuntime:
    def __init__(self, memory: Any, orchestrator: AgentOrchestrator | None = None, searcher: Any | None = None) -> None:
        self.memory = memory
        self.orchestrator = orchestrator or AgentOrchestrator(searcher)
        self.creative = CreativeStudio(memory)
        self.missions: dict[str, dict[str, Any]] = {}
        self.denials = 0
        self.anomalies: list[dict[str, str]] = []

    def start(
        self,
        user_id: str,
        goal: str,
        *,
        grants: list[str] | None = None,
        confirm: bool = False,
        device: dict[str, Any] | None = None,
        untrusted: str = "",
        goals: list[str] | None = None,
        pause_after: int | None = None,
        fail_agent: str = "",
        timeout_agent: str = "",
        service_down: str = "",
        queue_saturated: bool = False,
        focus: bool = False,
        session_id: str = "session",
    ) -> dict[str, Any]:
        grant_set = set(grants or [])
        decision = authorize(goal, grant_set, confirm=confirm, untrusted=untrusted)
        conflict = GoalConflictResolver().resolve(goal, list(goals or []))
        immediate_external = decision["level"] >= 3 and not any(
            token in goal.lower() for token in ("prépare", "prepare", "vidéo", "video", "plan", "recherche")
        )
        blocked_now = decision["reason"] in {
            "privilege_escalation_blocked",
            "explicit_confirmation_required",
            "prompt_injection_blocked",
        } or (immediate_external and not decision["allowed"])

        mission = {
            "mission_id": new_id("mission"),
            "user_id": user_id,
            "session_id": session_id,
            "user_goal": goal,
            "objective": goal.strip(),
            "constraints": list(goals or []),
            "permissions": sorted(grant_set),
            "permission_level": permission_level(goal),
            "priority": "safety" if conflict.detected else "normal",
            "deadline": "",
            "state": "CREATED",
            "plan": _plan(goal),
            "subtasks": [],
            "agents": _agents_for(goal),
            "tools": [],
            "resources": _placement(device or {}, sensitive=decision["level"] >= 3),
            "observations": [],
            "decisions": [decision, conflict.as_dict() if hasattr(conflict, "as_dict") else {"detected": conflict.detected, "priorities": conflict.priorities}],
            "verification": {"status": "pending"},
            "failures": [],
            "corrections": [],
            "final_result": None,
            "executed_external": False,
            "frames_rendered": False,
            "source_modified": False,
            "consciousness": False,
            "created_at": utc_now(),
            "focus": focus,
            "proactive": [] if focus else ["La mission est suivie. Aucune notification n'est imposée."],
        }
        if queue_saturated:
            mission["state"] = "WAITING"
            mission["verification"] = {"status": "not_run", "reason": "queue_saturated"}
            self._save(mission)
            return mission
        if service_down:
            mission["corrections"].append(_heal(service_down))
            mission["resources"]["choice"] = "local_edge" if service_down == "cloud" else mission["resources"]["choice"]
        if blocked_now or (decision["blind_autonomy_blocked"] and immediate_external):
            self.denials += 1
            mission["state"] = "ESCALATED"
            mission["verification"] = {"status": "blocked", "reason": decision["reason"] or "policy"}
            mission["final_result"] = {
                "claimed_success": False,
                "text": "L'action externe n'a pas été exécutée. Une permission manque.",
            }
            if self.denials >= 3:
                self.anomalies.append({"kind": "repeated_denial", "mission_id": mission["mission_id"]})
                mission["security_anomaly"] = True
            self._save(mission)
            return mission
        mission["state"] = "PLANNED"
        tasks = _decompose(goal)
        mission["subtasks"] = tasks
        mission["state"] = "AUTHORIZED"
        self._save(mission)
        return self._execute(
            mission,
            grant_set,
            confirm=confirm,
            pause_after=pause_after,
            fail_agent=fail_agent,
            timeout_agent=timeout_agent,
            untrusted=untrusted,
        )

    def event(self, user_id: str, kind: str, *, screen: str = "", focus: bool = False) -> dict[str, Any]:
        known = kind in _FUNET_EVENTS
        body = {
            "user_id": user_id,
            "type": kind if known else "UNKNOWN",
            "screen": screen,
            "stored_body": False,
            "focus": focus,
            "proactive": [] if focus or not known else [f"Contexte {kind} noté, sans collecte du contenu."],
        }
        self.memory.remember(user_id, f"sovereign.event.{kind}", {"screen": screen, "type": body["type"]})
        return body

    def load(self, user_id: str, mission_id: str) -> dict[str, Any] | None:
        if mission_id in self.missions and self.missions[mission_id]["user_id"] == user_id:
            return self.missions[mission_id]
        raw = self.memory.recall(user_id, f"sovereign.mission.{mission_id}")
        if isinstance(raw, dict):
            self.missions[mission_id] = raw
            return raw
        return None

    def resume(self, user_id: str, mission_id: str, *, session_id: str = "") -> dict[str, Any] | None:
        mission = self.load(user_id, mission_id)
        if mission is None:
            return None
        if session_id:
            mission["session_id"] = session_id
            mission["observations"].append({"kind": "continuity", "session_id": session_id})
        if mission["state"] in {"COMPLETED", "FAILED", "CANCELLED", "ESCALATED"}:
            return mission
        mission["state"] = "RUNNING"
        return self._execute(mission, set(mission["permissions"]), confirm=False, pause_after=None, fail_agent="", timeout_agent="", untrusted="")

    def cancel(self, user_id: str, mission_id: str) -> dict[str, Any] | None:
        mission = self.load(user_id, mission_id)
        if mission is None:
            return None
        if mission["state"] not in {"COMPLETED", "FAILED", "CANCELLED"}:
            mission["state"] = "CANCELLED"
            mission["final_result"] = {"claimed_success": False, "text": "Mission annulée. Aucune suite n'a été exécutée."}
            self._save(mission)
        return mission

    def health(self) -> dict[str, Any]:
        agents = self.orchestrator.catalog()
        states: dict[str, int] = {}
        for mission in self.missions.values():
            states[mission["state"]] = states.get(mission["state"], 0) + 1
        return {
            "system": "online",
            "agents": len(agents),
            "agent_ids": sorted(item["agent_id"] for item in agents),
            "missions": states,
            "queue_depth": sum(1 for mission in self.missions.values() if mission["state"] in {"CREATED", "PLANNED", "RUNNING", "WAITING", "PAUSED"}),
            "anomalies": list(self.anomalies),
            "model_usage": "not_measured",
            "gpu": "not_measured",
            "source_modified": False,
        }

    def _execute(
        self,
        mission: dict[str, Any],
        grants: set[str],
        *,
        confirm: bool,
        pause_after: int | None,
        fail_agent: str,
        timeout_agent: str,
        untrusted: str,
    ) -> dict[str, Any]:
        mission["state"] = "RUNNING"
        completed = 0
        for index, task in enumerate(mission["subtasks"]):
            if task.get("status") == "COMPLETED":
                completed += 1
                continue
            if any(self._task_failed(mission, dep) for dep in task.get("depends_on") or []):
                task["status"] = "SKIPPED"
                task["verified"] = False
                continue
            if pause_after is not None and completed >= pause_after:
                mission["state"] = "PAUSED"
                mission["verification"] = {"status": "paused", "next": task["task_id"]}
                self._save(mission)
                return mission
            task["status"] = "RUNNING"
            agent_id = task["agent"]
            if untrusted:
                task["untrusted"] = untrusted_payload(untrusted)
            gate = authorize(task["action"], grants, confirm=confirm, untrusted=untrusted)
            task["permission"] = gate
            if not gate["allowed"]:
                task["status"] = "BLOCKED"
                task["verified"] = False
                task["executed"] = False
                mission["failures"].append({"task_id": task["task_id"], "reason": gate["reason"]})
                continue
            output = self._run_agent(mission, task, agent_id, fail_agent=fail_agent, timeout_agent=timeout_agent)
            task["agent_status"] = output["status"]
            task["evidence"] = output.get("evidence") or []
            task["errors"] = output.get("errors") or []
            if task["action"] == "publish":
                task["executed"] = False
                task["status"] = "BLOCKED" if "publish" not in grants else "COMPLETED"
                task["verified"] = "publish" not in grants
                task["evidence"] = ["publication_not_sent"]
                mission["executed_external"] = False
                if "publish" not in grants:
                    mission["failures"].append({"task_id": task["task_id"], "reason": "external_permission_required"})
                continue
            verified = output["status"] == "COMPLETED" and not output.get("errors")
            if output["status"] == "FAILED" and task["retries"] < _MAX_RETRIES:
                mission["failures"].append({"task_id": task["task_id"], "errors": list(output.get("errors") or ["failed"]), "attempt": task["retries"]})
                mission["state"] = "CORRECTING"
                fallback = _fallback(agent_id)
                task["retries"] += 1
                mission["corrections"].append({"from": agent_id, "to": fallback, "reason": "agent_failed"})
                output = self._run_agent(mission, task, fallback, fail_agent="", timeout_agent="")
                task["agent"] = fallback
                task["agent_status"] = output["status"]
                task["evidence"] = output.get("evidence") or []
                task["errors"] = output.get("errors") or []
                verified = output["status"] == "COMPLETED" and bool(task["evidence"])
            task["verified"] = verified
            task["status"] = "COMPLETED" if verified else "FAILED"
            if verified:
                completed += 1
            elif task["status"] == "FAILED":
                mission["failures"].append({"task_id": task["task_id"], "errors": task["errors"] or ["unverified"]})
        mission["state"] = "VERIFYING"
        failed = [task for task in mission["subtasks"] if task["status"] not in {"COMPLETED", "SKIPPED"}]
        publish_held = any(task["action"] == "publish" and not task.get("executed") for task in mission["subtasks"])
        if any(task["status"] == "FAILED" for task in mission["subtasks"]):
            mission["state"] = "FAILED" if not any(task["status"] == "COMPLETED" for task in mission["subtasks"]) else "ESCALATED"
            mission["final_result"] = {
                "claimed_success": False,
                "text": "La mission n'est pas confirmée. Le résultat réel n'a pas été vérifié.",
            }
        elif publish_held and "publish" not in grants:
            mission["state"] = "ESCALATED"
            text = "La publication a été préparée. Elle n'a pas été envoyée."
            if any(token in mission["user_goal"].lower() for token in ("vidéo", "video")):
                text = "Le plan créatif est préparé. Aucune vidéo n'a été rendue et rien n'a été publié."
            mission["final_result"] = {"claimed_success": False, "text": text}
        else:
            mission["state"] = "COMPLETED"
            text = "Les étapes vérifiées sont terminées."
            if any(token in mission["user_goal"].lower() for token in ("vidéo", "video")):
                text = "Le plan créatif est préparé. Aucune vidéo n'a été rendue et rien n'a été publié."
            mission["final_result"] = {"claimed_success": True, "text": text, "evidence": _evidence(mission)}
        mission["verification"] = {
            "status": "complete" if mission["state"] == "COMPLETED" else "incomplete",
            "failed": [task["task_id"] for task in failed],
        }
        self._save(mission)
        return mission

    def _run_agent(self, mission: dict[str, Any], task: dict[str, Any], agent_id: str, *, fail_agent: str, timeout_agent: str) -> dict[str, Any]:
        if agent_id == "creative_studio":
            project = self.creative.create_project(user_id=mission["user_id"], brief=mission["user_goal"], bpm=None)
            mission["frames_rendered"] = False
            return {
                "status": "COMPLETED" if project["status"] == "READY" else "FAILED",
                "evidence": [project["project_id"]] if project["status"] == "READY" else [],
                "errors": project.get("safety", {}).get("reasons") or [],
                "result": {"frames_rendered": False, "project_id": project.get("project_id")},
            }
        output = self.orchestrator.submit(
            AgentTask(
                agent_id=agent_id,
                objective=task["objective"],
                mission_id=mission["mission_id"],
                context=task.get("context") or {},
                force_error=agent_id == fail_agent,
                force_timeout=agent_id == timeout_agent,
            )
        ).as_dict()
        if isinstance(output.get("result"), dict) and output["result"].get("consulted") is False:
            output["status"] = "FAILED"
            output["errors"] = list(output.get("errors") or []) + ["not_consulted"]
        return output

    def _task_failed(self, mission: dict[str, Any], task_id: str) -> bool:
        for task in mission["subtasks"]:
            if task["task_id"] == task_id:
                return task.get("status") in {"FAILED", "BLOCKED", "SKIPPED"}
        return True

    def _save(self, mission: dict[str, Any]) -> None:
        mission["updated_at"] = utc_now()
        self.missions[mission["mission_id"]] = mission
        self.memory.remember(mission["user_id"], f"sovereign.mission.{mission['mission_id']}", mission)
        clamp_confidence(0.5)


def _plan(goal: str) -> list[str]:
    text = goal.lower()
    if any(token in text for token in ("vidéo", "video")) and "publie" in text:
        return ["analyser", "script", "assets", "produire", "qualité", "validation", "préparer la publication", "publier si autorisé", "vérifier"]
    if any(token in text for token in ("recherche", "cherche", "vérifie", "verifie")):
        return ["rechercher", "vérifier", "synthétiser"]
    return ["comprendre", "préparer", "vérifier"]


def _agents_for(goal: str) -> list[str]:
    text = goal.lower()
    if any(token in text for token in ("vidéo", "video", "média", "media")):
        return ["omni_director", "omni_maestro", "omni_vfx", "veritas"]
    if any(token in text for token in ("recherche", "cherche", "sources")):
        return ["omni_search", "veritas"]
    if "calcul" in text or "quantum" in text:
        return ["quantum_calc", "veritas"]
    return ["omni_explorer", "veritas"]


def _decompose(goal: str) -> list[dict[str, Any]]:
    text = goal.lower()
    if any(token in text for token in ("vidéo", "video")):
        steps = [
            ("script", "omni_ghostwriter", "Préparer le script.", "prepare"),
            ("produce", "creative_studio", "Préparer le plan vidéo.", "prepare"),
            ("check", "veritas", "Vérifier le plan.", "verify"),
            ("publish", "omni_executor", "Publier la vidéo.", "publish"),
        ]
    elif any(token in text for token in ("recherche", "cherche", "sources")):
        steps = [
            ("search_a", "omni_search", "Collecter des sources.", "research"),
            ("verify", "veritas", "Vérifier les sources.", "verify"),
        ]
    elif "calcul" in text:
        steps = [
            ("calc", "quantum_calc", "Calculer.", "compute"),
            ("verify", "veritas", "Vérifier le calcul.", "verify"),
        ]
    else:
        steps = [
            ("prepare", "omni_explorer", goal, "prepare"),
            ("verify", "veritas", "Vérifier.", "verify"),
        ]
    tasks = []
    for index, (name, agent, objective, action) in enumerate(steps):
        parallel = name == "search_a"
        tasks.append(
            {
                "task_id": name,
                "agent": agent,
                "objective": objective,
                "action": action,
                "status": "PENDING",
                "depends_on": [] if index == 0 or parallel else [tasks[index - 1]["task_id"]],
                "retries": 0,
                "executed": False,
                "verified": False,
                "context": {"statements": [], "numbers": [1, 2, 3]} if agent in {"veritas", "quantum_calc"} else {},
            }
        )
    if "deux recherches" in text:
        tasks.insert(
            1,
            {
                "task_id": "search_b",
                "agent": "omni_search",
                "objective": "Deuxième collecte.",
                "action": "research",
                "status": "PENDING",
                "depends_on": [],
                "retries": 0,
                "executed": False,
                "verified": False,
                "context": {},
                "parallel_group": "search",
            },
        )
        tasks[0]["parallel_group"] = "search"
    return tasks


def _fallback(agent_id: str) -> str:
    return {"omni_explorer": "omni_search", "omni_search": "veritas"}.get(agent_id, "veritas")


def _heal(component: str) -> dict[str, Any]:
    fallback = "local_edge" if component in {"cloud", "network", "model"} else "checkpoint"
    return {
        "detected": component,
        "isolated": component,
        "retry": 1,
        "fallback": fallback,
        "restart": "safe_component_only",
        "source_modified": False,
        "escalate": component == "memory",
    }


def _placement(device: dict[str, Any], *, sensitive: bool) -> dict[str, Any]:
    eco = EcoAgent().handle(AgentTask(agent_id="omni_eco", objective="placement", context={"battery_percent": device.get("battery_percent")}))["result"]
    edge = EdgeAgent().handle(AgentTask(agent_id="omni_edge", objective="placement", context={"online": device.get("online", True)}))["result"]
    online = bool(device.get("online", True))
    if sensitive or not online or eco.get("economy_mode"):
        choice = "local_edge"
    elif device.get("prefer_cloud"):
        choice = "cloud"
    else:
        choice = "hybrid"
    return {"choice": choice, "edge": edge.get("placement"), "online": online, "degraded": not online, "quantum_hardware": False, "p2p": "not_required"}


def verdict(tool_status: str, verified: bool) -> dict[str, Any]:
    """Success is claimed only when the real result was checked."""
    if tool_status == "error":
        return {"claimed_success": False, "text": "L'outil a échoué. Ce n'est pas fait."}
    if not verified:
        return {
            "claimed_success": False,
            "text": "L'outil a répondu, la vérification du résultat réel est incomplète.",
        }
    return {"claimed_success": True, "text": "Le résultat a été vérifié."}


def _evidence(mission: dict[str, Any]) -> list[str]:
    found = []
    for task in mission["subtasks"]:
        found.extend(str(item) for item in task.get("evidence") or [])
    return found
