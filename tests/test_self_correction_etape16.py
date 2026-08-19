"""Étape 16 — Self Correction Engine (extends existing package, no parallel brain)."""

from __future__ import annotations

from app.action_engine.catalog import ActionCatalog
from app.action_engine.engine import AdvancedActionEngine
from app.action_engine.funet_registration import register_funet_actions
from app.main import create_app
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.self_correction_engine.correction_core import SelfCorrectionCore
from app.self_correction_engine.self_correction_engine_engine import (
    SelfCorrectionEngine,
)
from app.services.engine_registry import advanced_action_engine


def test_openapi_exposes_correction_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/correction/detect",
        "/v1/jarvis/correction/verify-before",
        "/v1/jarvis/correction/verify-after",
        "/v1/jarvis/correction/recover",
        "/v1/jarvis/correction/feedback",
        "/v1/jarvis/correction/diagnose",
        "/v1/jarvis/correction/assist",
    ):
        assert p in paths


def test_public_contract_lists_correction():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/correction/detect" in joined
    assert "POST /v1/jarvis/correction/assist" in joined


def test_detect_ambiguous_asks_precision():
    core = SelfCorrectionCore()
    data = core.detect(
        user_id="u16a",
        kind="ambiguous",
        text="ouvre ça",
        action="CLARIFY",
        confidence=0.4,
    )
    assert data["findings"]
    assert data["severity"] in {"medium", "high"}
    assert "préciser" in data["message"].lower() or data.get("needsUserInput")
    assert data["autoApplied"] is False


def test_user_correction_understanding():
    core = SelfCorrectionCore()
    data = core.learn_from_feedback(
        user_id="u16b",
        text="Non Jarvis, je voulais ouvrir Flow",
        consent_store=False,
    )
    assert data["success"] is True
    assert data.get("correctedAction") == "OPEN_FLOW"
    assert data["autoApplied"] is False
    assert "flow" in data["message"].lower()


def test_feedback_alias_requires_consent_then_stores():
    mem = MemoryPersonalizationEngine()
    core = SelfCorrectionCore(memory=mem)
    denied = core.learn_from_feedback(
        user_id="u16c",
        text="Quand je dis réunion, je parle de Fusion",
        consent_store=False,
    )
    assert denied["success"] is False
    assert "consent" in denied["message"].lower()

    ok = core.learn_from_feedback(
        user_id="u16c",
        text="Quand je dis réunion, je parle de Fusion",
        consent_store=True,
    )
    assert ok["success"] is True
    assert ok.get("learned") is True
    prefs = mem.get_preferences("u16c")
    assert prefs.get("intent.alias.reunion") == "OPEN_FUSION"


def test_action_failed_never_silent():
    catalog = ActionCatalog()
    register_funet_actions(catalog)
    engine = SelfCorrectionEngine()
    action = AdvancedActionEngine(catalog, correction=engine)
    data = action.report_result(
        user_id="u16d",
        action_id="CREATE_POST",
        success=False,
        error_code="HOST_UNAVAILABLE",
        detail=None,
    )
    assert data["success"] is False
    assert data["action"] == "CLARIFY"
    assert data["message"]
    assert "publier" in data["message"].lower() or "réessayer" in data["message"].lower()
    assert data["payload"].get("selfCorrection") is True
    assert data["payload"].get("neverSilent") is True


def test_verify_after_reevaluates_confidence():
    core = SelfCorrectionCore()
    data = core.verify_after(
        user_id="u16e",
        action_id="OPEN_FLOW",
        success=True,
        initial_confidence=0.8,
    )
    assert data["status"] == "confirmed"
    assert data["reevaluatedConfidence"] > 0.8


def test_diagnose_reports_modules():
    core = SelfCorrectionCore(memory=MemoryPersonalizationEngine())
    data = core.diagnose(user_id="u16f")
    assert data["success"] is True
    assert "modules" in data
    assert data["modules"].get("self_correction") == "ok"
    assert data["payload"].get("securityUnchanged") is True
    assert data["autoApplied"] is False


def test_registry_action_uses_correction():
    data = advanced_action_engine.report_result(
        user_id="u16g",
        action_id="OPEN_CHAT",
        success=False,
        error_code="TIMEOUT",
    )
    assert data["success"] is False
    assert data["message"]
    assert data["payload"].get("selfCorrection") is True
