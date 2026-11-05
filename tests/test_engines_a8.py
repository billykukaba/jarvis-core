"""A8 engines, connectors, secrets, API and Phase A compatibility."""

from __future__ import annotations

import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.engines import audit_log
from app.engines.compat import catalog_counts, phase_a_matrix
from app.engines.connectors import ConnectorGate, attempt_connector
from app.engines.health import health_report
from app.engines.registry import list_engines, run_engine
from app.engines.router import engines_router
from app.engines.secrets import assert_no_plaintext_secret, secrets_status


class EnginesA8Tests(unittest.TestCase):
    def setUp(self) -> None:
        audit_log.clear()

    def test_registry_and_health_stay_local(self) -> None:
        self.assertEqual(len(list_engines()), 35)
        report = health_report(light=True)
        self.assertEqual(report["logical_engines"], 35)
        self.assertFalse(report["azure_used"])
        self.assertFalse(report["external_execution"])
        self.assertFalse(report["second_orchestrator"])
        self.assertFalse(report["second_memory"])
        self.assertFalse(report["second_cycle"])
        self.assertIn("vosk", report["adapters"])
        self.assertIn("webrtc", report["adapters"])
        self.assertFalse(report["adapters"]["webrtc"].get("two_devices"))
        self.assertIs(report["adapters"]["speech_sapi"].get("probed"), False)
        provider = run_engine("provider_adapter", {})
        self.assertEqual(provider["result"]["providers"]["azure"]["status"], "not_connected")

    def test_connector_gate_blocks_external_and_private(self) -> None:
        denied = attempt_connector("Publie ce message.")
        self.assertEqual(denied["status"], "BLOCKED")
        self.assertFalse(denied["connector_called"])
        self.assertFalse(denied["executed"])
        private = attempt_connector("prépare la note", private_payload={"send_private": True})
        self.assertEqual(private["status"], "BLOCKED")
        self.assertEqual(private["reason"], "private_data_stays_local")
        prepared = attempt_connector("Prépare le dossier.", grants=["prepare"], confirm=False)
        self.assertEqual(prepared["status"], "PREPARED")
        self.assertFalse(prepared["connector_called"])
        self.assertFalse(prepared["executed"])
        timed = ConnectorGate().attempt("Prépare le dossier.", timeout_ms=1)
        self.assertEqual(timed["status"], "TIMEOUT")
        self.assertFalse(timed["executed"])

    def test_audit_log_redacts_secrets(self) -> None:
        entry = audit_log.record(
            "probe",
            detail={"password": "secret-value", "note": "token=abc123", "safe": "ok"},
        )
        self.assertEqual(entry["detail"]["password"], "[REDACTED]")
        self.assertIn("[REDACTED]", entry["detail"]["note"])
        self.assertEqual(entry["detail"]["safe"], "ok")
        self.assertFalse(entry["private_leak"])
        self.assertNotIn("secret-value", str(audit_log.recent()))

    def test_secrets_status_never_returns_values(self) -> None:
        status = secrets_status()
        self.assertFalse(status["values_exposed"])
        self.assertFalse(status["stored_in_source"])
        self.assertIn("present", status)
        self.assertTrue(assert_no_plaintext_secret("selected = local"))
        self.assertFalse(assert_no_plaintext_secret('openai_api_key = "sk-test"'))

    def test_phase_a_compatibility_and_catalog_counts(self) -> None:
        matrix = phase_a_matrix()
        self.assertTrue(matrix["all_imports_ok"])
        self.assertFalse(matrix["physical_device_validation"])
        ids = [item["id"] for item in matrix["items"]]
        self.assertEqual(ids, ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"])
        counts = catalog_counts()
        self.assertEqual(counts["agents"], 20)
        self.assertEqual(counts["profiles"], 110)
        self.assertEqual(counts["logical_engines"], 35)

    def test_engines_http_api(self) -> None:
        app = FastAPI()
        app.include_router(engines_router)
        client = TestClient(app)
        listed = client.get("/engines")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["count"], 35)
        health = client.get("/engines/health")
        self.assertEqual(health.status_code, 200)
        self.assertFalse(health.json()["azure_used"])
        compat = client.get("/engines/compat")
        self.assertEqual(compat.status_code, 200)
        self.assertTrue(compat.json()["matrix"]["all_imports_ok"])
        secrets = client.get("/engines/secrets/status")
        self.assertEqual(secrets.status_code, 200)
        self.assertFalse(secrets.json()["values_exposed"])
        blocked = client.post(
            "/engines/connectors/attempt",
            json={"action": "Publie ce message.", "confirm": False},
        )
        self.assertEqual(blocked.status_code, 200)
        self.assertEqual(blocked.json()["status"], "BLOCKED")
        self.assertFalse(blocked.json()["executed"])
        ran = client.post("/engines/run", json={"engine_id": "permission", "payload": {"text": "bonjour"}})
        self.assertEqual(ran.status_code, 200)
        self.assertFalse(ran.json()["result"]["authorized_action"])
        self.assertFalse(ran.json()["external_execution"])


if __name__ == "__main__":
    unittest.main()
