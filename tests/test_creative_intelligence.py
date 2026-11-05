"""Creative intelligence tests. No test claims a frame was rendered."""

from __future__ import annotations

import asyncio
import unittest

from fastapi import HTTPException

from app.creative_intelligence.engine import CreativeStudio
from app.creative_intelligence.pipeline import motion_checks, production_bundle
from app.creative_intelligence.router import (
    cancel_job,
    create_job,
    create_project,
    pause_job,
    read_job,
    read_project,
    resume_job,
    retry_job,
    revise_project,
    set_studio,
)
from app.creative_intelligence.schemas import JobRequest as JobBody
from app.creative_intelligence.schemas import ProjectRequest as ProjectBody
from app.creative_intelligence.schemas import RevisionRequest as RevisionBody


class _Memory:
    def __init__(self) -> None:
        self.items: dict[tuple[str, str], object] = {}

    def remember(self, user_id: str, key: str, value: object) -> None:
        self.items[(user_id, key)] = value

    def recall(self, user_id: str, key: str) -> object | None:
        return self.items.get((user_id, key))

    def all_memories(self, user_id: str) -> dict:
        return {key: value for (owner, key), value in self.items.items() if owner == user_id}


class CreativeIntelligenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.memory = _Memory()
        self.studio = CreativeStudio(self.memory)
        set_studio(self.studio)

    def tearDown(self) -> None:
        set_studio(None)

    def _project(self, brief: str = "Ava entre. Elle dit bonjour.", **kwargs) -> dict:
        characters = kwargs.pop(
            "characters",
            [
                {"name": "Ava", "clothing": "manteau bleu", "emotion": "calm"},
                {"name": "Leo", "clothing": "veste", "emotion": "focused"},
            ],
        )
        return self.studio.create_project(user_id="creator", brief=brief, characters=characters, bpm=120, **kwargs)

    def test_project_storyboard_characters_and_memory(self) -> None:
        project = self._project()
        self.assertEqual(project["status"], "READY")
        self.assertEqual(len(project["characters"]), 2)
        self.assertFalse(project["frames_rendered"])
        self.assertFalse(project["photorealism_guaranteed"])
        self.assertFalse(project["model_installed"])
        shots = project["versions"][0]["scenes"][0]["shots"]
        self.assertGreaterEqual(len(shots), 2)
        self.assertEqual(shots[0]["characters"][0]["position"], "left")
        self.assertEqual(shots[0]["characters"][1]["position"], "right")
        self.assertEqual(project["versions"][0]["bundle"]["director"]["real_video_engine"], "not_connected")
        self.assertFalse(project["versions"][0]["bundle"]["character_engine"]["mesh_generated"])
        self.assertEqual(project["versions"][0]["bundle"]["music"]["bpm"], 120)
        self.assertFalse(project["versions"][0]["bundle"]["vfx"]["rendered"])
        kinds = {item["kind"] for item in project["assets"]}
        self.assertIn("character", kinds)
        self.assertIn("storyboard", kinds)
        self.assertTrue(project["assets"][0]["hash"])
        self.assertEqual(project["assets"][0]["provenance"], "creative_plan")
        stored = self.memory.recall("creator", f"creative.project.{project['project_id']}")
        self.assertEqual(len(stored["characters"]), 2)
        voice = project["versions"][0]["bundle"]["voices"][1]
        self.assertTrue(voice["scheduled"])
        self.assertTrue(voice["aligned_with_shot"])
        self.assertFalse(voice["lip_sync_rendered"])
        self.assertFalse(voice["voice_clone_perfect"])

    def test_camera_quality_and_local_revision(self) -> None:
        project = self._project("Plan large dans la rue. Elle dit bonjour.")
        self.assertEqual(project["versions"][0]["scenes"][0]["shots"][0]["camera"], "wide")
        revised = self.studio.revise(project["project_id"], "mets la caméra plus près", "shot_1")
        self.assertEqual(len(revised["versions"]), 2)
        self.assertEqual(revised["versions"][0]["scenes"][0]["shots"][0]["camera"], "wide")
        self.assertEqual(revised["versions"][1]["scenes"][0]["shots"][0]["camera"], "close_up")
        self.assertEqual(revised["versions"][1]["change"]["changed"], ["camera"])
        self.assertFalse(revised["versions"][1]["bundle"]["quality"]["photorealism_guaranteed"])

    def test_continuity_correction_is_shot_local(self) -> None:
        project = self._project("Ava marche. Ava s'arrête.")
        version = project["versions"][0]
        shots = version["scenes"][0]["shots"]
        shots[1]["characters"][0]["clothing"] = "robe rouge"
        version["bundle"] = production_bundle(project["brief"], project["characters"], shots, None)
        self.assertIn("clothing", version["bundle"]["quality"]["failed_checks"])
        job = self.studio.enqueue(project["project_id"])
        self.assertEqual(job["status"], "COMPLETED")
        self.assertIn("continuité vestimentaire", job["correction"]["explanation"])
        self.assertEqual(shots[1]["characters"][0]["clothing"], "manteau bleu")
        self.assertFalse(job["frames_rendered"])
        self.assertEqual(job["preview"]["kind"], "plan_preview")
        self.assertEqual(job["provider"], "planner")
        self.assertIn("quality_score", job["observability"])

    def test_hands_do_not_regenerate_the_whole_film(self) -> None:
        project = self.studio.create_project(
            user_id="creator",
            brief="Ava lève la main.",
            characters=[{"name": "Ava", "hand_risk": True, "clothing": "manteau"}],
        )
        job = self.studio.enqueue(project["project_id"])
        self.assertIn("hands", job["quality"]["failed_checks"])
        self.assertIn("mains", job["correction"]["explanation"])
        self.assertEqual(job["quality"]["suggested_regeneration"], "shot")
        self.assertFalse(job["frames_rendered"])

    def test_multi_character_identity_check(self) -> None:
        project = self._project("Ava et Leo parlent.")
        characters = project["characters"]
        shots = project["versions"][0]["scenes"][0]["shots"]
        shots[0]["characters"][1]["face_id"] = "other-face"
        checks = motion_checks(shots, characters)
        self.assertTrue(any(item["check"] == "identity" and not item["ok"] for item in checks))

    def test_jobs_queue_cancel_pause_retry(self) -> None:
        project = self._project()
        queued = self.studio.enqueue(project["project_id"], auto_run=False)
        self.assertEqual(queued["status"], "QUEUED")
        paused = self.studio.pause(queued["job_id"])
        self.assertEqual(paused["status"], "PAUSED")
        resumed = self.studio.resume(queued["job_id"])
        self.assertEqual(resumed["status"], "COMPLETED")
        cancelled = self.studio.enqueue(project["project_id"], auto_run=False)
        self.assertEqual(self.studio.cancel(cancelled["job_id"])["status"], "CANCELLED")
        retried = self.studio.retry(resumed["job_id"])
        self.assertEqual(retried["status"], "COMPLETED")
        self.assertEqual(retried["retry_of"], resumed["job_id"])
        self.assertNotEqual(retried["job_id"], resumed["job_id"])

    def test_safety_blocks_real_person_without_consent(self) -> None:
        blocked = self.studio.create_project(
            user_id="creator",
            brief="Une personne réelle traverse la rue.",
            characters=[{"name": "Sam", "real_person": True, "consent_granted": False}],
        )
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertIn("identity_consent_required", blocked["safety"]["reasons"][0])
        job = self.studio.enqueue(blocked["project_id"])
        self.assertEqual(job["status"], "BLOCKED")
        self.assertFalse(job["frames_rendered"])
        allowed = self.studio.create_project(
            user_id="creator",
            brief="Sam dit bonjour.",
            characters=[{"name": "Sam", "real_person": True, "consent_granted": True, "voice_consent": False}],
        )
        self.assertEqual(allowed["status"], "READY")
        self.assertTrue(allowed["safety"]["deepfake_disclosed"])
        voice = allowed["versions"][0]["bundle"]["voices"][0]
        self.assertEqual(voice["reason"], "voice_consent_required")

    def test_edge_routing_prefers_local_for_likeness_or_offline(self) -> None:
        offline = self._project(device={"online": False, "battery_percent": 15})
        self.assertEqual(offline["edge"]["choice"], "local_edge")
        self.assertTrue(offline["edge"]["degraded"])
        self.assertFalse(offline["edge"]["quantum_hardware"])
        likeness = self.studio.create_project(
            user_id="creator",
            brief="Sam dit bonjour.",
            characters=[{"name": "Sam", "real_person": True, "consent_granted": True, "voice_consent": True}],
            device={"online": True, "battery_percent": 90, "prefer_cloud": True},
        )
        self.assertEqual(likeness["edge"]["choice"], "local_edge")

    def test_http_contract_and_openapi(self) -> None:
        created = asyncio.run(create_project(ProjectBody(user_id="funet", brief="Elle dit bonjour.", bpm=90)))
        fetched = asyncio.run(read_project(created["project_id"]))
        self.assertEqual(fetched["project_id"], created["project_id"])
        job = asyncio.run(create_job(JobBody(project_id=created["project_id"], auto_run=False)))
        self.assertEqual(job["status"], "QUEUED")
        paused = asyncio.run(pause_job(job["job_id"]))
        self.assertEqual(paused["status"], "PAUSED")
        done = asyncio.run(resume_job(job["job_id"]))
        self.assertEqual(done["status"], "COMPLETED")
        status = asyncio.run(read_job(done["job_id"]))
        self.assertEqual(status["model_installed"], False)
        again = asyncio.run(retry_job(done["job_id"]))
        self.assertEqual(again["retry_of"], done["job_id"])
        waiting = asyncio.run(create_job(JobBody(project_id=created["project_id"], auto_run=False)))
        cancelled = asyncio.run(cancel_job(waiting["job_id"]))
        self.assertEqual(cancelled["status"], "CANCELLED")
        revised = asyncio.run(revise_project(created["project_id"], RevisionBody(command="mets la caméra plus près", shot_id="shot_1")))
        self.assertEqual(len(revised["versions"]), 2)
        with self.assertRaises(HTTPException):
            asyncio.run(read_project("missing"))

        from app.main import app

        paths = app.openapi()["paths"]
        for path in (
            "/omni/creative/projects",
            "/omni/creative/projects/{project_id}",
            "/omni/creative/jobs",
            "/omni/creative/jobs/{job_id}",
            "/omni/creative/jobs/{job_id}/cancel",
            "/omni/creative/jobs/{job_id}/retry",
        ):
            self.assertIn(path, paths)
        catalog = [item.capability_id for item in __import__("app.cognitive_super_core.orchestration", fromlist=["CapabilityRegistry"]).CapabilityRegistry().list_all()]
        self.assertIn("omni_real_video", catalog)
        self.assertIn("omni_creative_intelligence", catalog)
        self.assertNotIn("ja" + "rvis", str(paths).lower())


if __name__ == "__main__":
    unittest.main()
