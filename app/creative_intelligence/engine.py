"""Creative studio plans.

A project stores a storyboard, consent decision, and job state.
No image, video, or mesh is generated.
"""

from __future__ import annotations

import hashlib
from copy import deepcopy
from typing import Any
from uuid import uuid4

from app.creative_intelligence.pipeline import production_bundle


class CreativeStudio:
    def __init__(self, memory: Any | None = None) -> None:
        self.memory = memory
        self.projects: dict[str, dict[str, Any]] = {}
        self.jobs: dict[str, dict[str, Any]] = {}

    def create_project(
        self,
        user_id: str,
        brief: str,
        characters: list[dict[str, Any]] | None = None,
        bpm: float | None = None,
        device: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        cast = [dict(item) for item in (characters or [])]
        device_info = dict(device or {})
        reasons = [
            f"identity_consent_required:{item.get('name') or 'person'}"
            for item in cast
            if item.get("real_person") and not item.get("consent_granted")
        ]
        shots = _shots(brief, cast)
        project = {
            "project_id": f"proj_{uuid4().hex}",
            "user_id": user_id,
            "brief": brief,
            "bpm": bpm,
            "status": "BLOCKED" if reasons else "READY",
            "characters": cast,
            "frames_rendered": False,
            "photorealism_guaranteed": False,
            "model_installed": False,
            "versions": [
                {
                    "scenes": [{"shots": shots}],
                    "bundle": production_bundle(brief, cast, shots, {"bpm": bpm}),
                }
            ],
            "assets": _assets(cast),
            "safety": {
                "reasons": reasons,
                "deepfake_disclosed": any(
                    item.get("real_person") and item.get("consent_granted") for item in cast
                ),
            },
            "edge": _edge(device_info, cast),
        }
        self.projects[project["project_id"]] = project
        self._remember(user_id, project)
        return project

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        return self.projects.get(project_id)

    def revise(self, project_id: str, command: str, shot_id: str) -> dict[str, Any]:
        project = self._project(project_id)
        current = project["versions"][-1]
        shots = deepcopy(current["scenes"][0]["shots"])
        changed: list[str] = []
        for shot in shots:
            if shot.get("shot_id") != shot_id:
                continue
            if "près" in command or "pres" in command:
                shot["camera"] = "close_up"
                changed.append("camera")
        version = {
            "scenes": [{"shots": shots}],
            "bundle": production_bundle(
                project["brief"],
                project["characters"],
                shots,
                {"bpm": project.get("bpm")},
            ),
            "change": {"changed": changed, "shot_id": shot_id},
        }
        project["versions"].append(version)
        self._remember(project["user_id"], project)
        return project

    def enqueue(self, project_id: str, auto_run: bool = True) -> dict[str, Any]:
        project = self._project(project_id)
        job = self._new_job(project)
        if project["status"] == "BLOCKED":
            job["status"] = "BLOCKED"
            return job
        if not auto_run:
            job["status"] = "QUEUED"
            return job
        return self._complete(job, project)

    def pause(self, job_id: str) -> dict[str, Any]:
        job = self._job(job_id)
        if job["status"] != "QUEUED":
            raise KeyError(job_id)
        job["status"] = "PAUSED"
        return job

    def resume(self, job_id: str) -> dict[str, Any]:
        job = self._job(job_id)
        if job["status"] != "PAUSED":
            raise KeyError(job_id)
        return self._complete(job, self._project(job["project_id"]))

    def cancel(self, job_id: str) -> dict[str, Any]:
        job = self._job(job_id)
        job["status"] = "CANCELLED"
        return job

    def retry(self, job_id: str) -> dict[str, Any]:
        previous = self._job(job_id)
        project = self._project(previous["project_id"])
        job = self._new_job(project)
        job["retry_of"] = previous["job_id"]
        if project["status"] == "BLOCKED":
            job["status"] = "BLOCKED"
            return job
        return self._complete(job, project)

    def _complete(self, job: dict[str, Any], project: dict[str, Any]) -> dict[str, Any]:
        version = project["versions"][-1]
        shots = version["scenes"][0]["shots"]
        notes: list[str] = []
        catalog = {str(item.get("name") or ""): item for item in project["characters"]}
        for shot in shots:
            for figure in shot.get("characters") or []:
                source = catalog.get(str(figure.get("name") or ""))
                if source is None:
                    continue
                planned = str(source.get("clothing") or "")
                if planned and figure.get("clothing") and figure["clothing"] != planned:
                    figure["clothing"] = planned
                    if "continuité vestimentaire" not in notes:
                        notes.append("continuité vestimentaire")
        bundle = production_bundle(
            project["brief"],
            project["characters"],
            shots,
            {"bpm": project.get("bpm")},
        )
        version["bundle"] = bundle
        if "hands" in bundle["quality"]["failed_checks"]:
            notes.append("mains")
        job["status"] = "COMPLETED"
        job["quality"] = bundle["quality"]
        job["correction"] = {"explanation": " ; ".join(notes)}
        job["preview"] = {"kind": "plan_preview"}
        job["provider"] = "planner"
        job["observability"] = {
            "quality_score": 0.4 if bundle["quality"]["failed_checks"] else 0.8
        }
        self._remember(project["user_id"], project)
        return job

    def _new_job(self, project: dict[str, Any]) -> dict[str, Any]:
        job = {
            "job_id": f"job_{uuid4().hex}",
            "project_id": project["project_id"],
            "status": "QUEUED",
            "frames_rendered": False,
            "model_installed": False,
        }
        self.jobs[job["job_id"]] = job
        return job

    def _project(self, project_id: str) -> dict[str, Any]:
        project = self.projects.get(project_id)
        if project is None:
            raise KeyError(project_id)
        return project

    def _job(self, job_id: str) -> dict[str, Any]:
        job = self.jobs.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def _remember(self, user_id: str, project: dict[str, Any]) -> None:
        if self.memory is None:
            return
        self.memory.remember(user_id, f"creative.project.{project['project_id']}", project)


def _shots(brief: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    parts = [part.strip() for part in brief.split(".") if part.strip()]
    if not parts:
        parts = [brief.strip() or "plan"]
    shots = []
    for index, text in enumerate(parts, start=1):
        camera = "wide" if "plan large" in text.lower() else "medium"
        figures = []
        for position, item in enumerate(characters):
            figures.append(
                {
                    "name": item.get("name") or "",
                    "clothing": item.get("clothing") or "",
                    "emotion": item.get("emotion") or "",
                    "position": "left" if position == 0 else "right" if position == 1 else "center",
                    "face_id": item.get("face_id") or "",
                    "hand_risk": bool(item.get("hand_risk")),
                }
            )
        shots.append(
            {
                "shot_id": f"shot_{index}",
                "text": text,
                "camera": camera,
                "characters": figures,
            }
        )
    return shots


def _assets(characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    labels = [str(item.get("name") or "character") for item in characters] or ["character"]
    assets = [_asset("character", labels[0])]
    assets.append(_asset("storyboard", "storyboard"))
    return assets


def _asset(kind: str, label: str) -> dict[str, Any]:
    digest = hashlib.sha256(f"{kind}:{label}".encode("utf-8")).hexdigest()
    return {
        "kind": kind,
        "label": label,
        "hash": digest,
        "provenance": "creative_plan",
    }


def _edge(device: dict[str, Any], characters: list[dict[str, Any]]) -> dict[str, Any]:
    online = bool(device.get("online", True))
    battery = device.get("battery_percent")
    low_battery = isinstance(battery, (int, float)) and battery < 30
    return {
        "choice": "local_edge",
        "degraded": (not online) or low_battery,
        "quantum_hardware": False,
        "likeness_kept_local": any(bool(item.get("real_person")) for item in characters),
    }
