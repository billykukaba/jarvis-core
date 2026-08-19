"""Étape 29 — Deep Reasoning & Strategic Planning Engine."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import deep_reasoning_engine as dr


def test_openapi_and_contract():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/deep-reasoning/reason" in paths
    assert "/v1/jarvis/deep-reasoning/what-if" in paths
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/deep-reasoning/assist" in joined


def test_status_compose_flags():
    r = dr.status(user_id="e29_st")
    p = r["payload"]
    assert p.get("notSecondGoalEngine") is True
    assert p.get("notSecondPlanner") is True
    assert p.get("neverAutoExecute") is True
    assert p.get("userDecides") is True
    assert p.get("noPaidLLM") is True
    assert r["autoApplied"] is False


def test_simple_fast_path():
    r = dr.reason(user_id="e29_simple", text="Ouvre mon profil")
    p = r["payload"]
    assert p.get("depth") == "simple"
    assert p.get("fastPath") is True
    assert p.get("strategies") == []


def test_complex_fusion_strategies():
    r = dr.reason(
        user_id="e29_fus",
        text="Aide-moi à organiser une Fusion avec mon équipe",
        constraints=[
            {"type": "time", "value": "demain 18h"},
            {"type": "permission", "value": "invite"},
        ],
        context={"preferredTime": "18:00"},
        depth="complex",
    )
    p = r["payload"]
    assert p.get("depth") in {"complex", "critical", "medium"}
    assert p.get("strategies")
    assert p.get("neverAutoExecute") is True
    assert p.get("userDecides") is True


def test_information_gap_no_invention():
    r = dr.reason(
        user_id="e29_gap",
        text="Organiser une Fusion avec mon projet",
        depth="complex",
        context={},
    )
    p = r["payload"]
    assert p.get("insufficientInformation") is True or p.get("informationGaps")
    assert p.get("neverInvent") is True or "manque" in (r.get("message") or "").lower()


def test_conflict_detection():
    r = dr.reason(
        user_id="e29_cf",
        text="Planifier une Fusion",
        constraints=[
            {"type": "time", "value": "asap immédiat"},
            {"type": "time", "value": "plus tard next month"},
        ],
        context={"preferredTime": "now", "depth": "complex"},
        depth="complex",
    )
    p = r["payload"]
    conflicts = p.get("conflicts") or {}
    assert conflicts.get("items") or conflicts.get("blocking") or p.get("strategies")


def test_what_if_no_execution():
    r = dr.what_if(
        user_id="e29_wi",
        text="Que se passe-t-il si je choisis l'approche minimale pour la Fusion ?",
    )
    p = r["payload"]
    assert p.get("executed") is False
    assert p.get("neverAutoExecute") is True
    assert p.get("hypothesisNotFact") is True


def test_plan_and_validate():
    r = dr.plan(
        user_id="e29_plan",
        text="Organiser une Fusion avec l'équipe projet",
        context={"preferredTime": "18h"},
    )
    p = r["payload"]
    assert p.get("planId")
    assert p.get("needsUserConfirmation") is True
    assert p.get("notSecondGoalEngine") is True
    v = dr.validate(user_id="e29_plan", plan_id=p["planId"])
    assert v["payload"].get("mode") == "validate"


def test_replan_on_change():
    planned = dr.plan(
        user_id="e29_re",
        title="Fusion équipe",
        text="Organiser Fusion",
        context={"preferredTime": "10h"},
    )
    pid = planned["payload"]["planId"]
    r = dr.replan(
        user_id="e29_re",
        plan_id=pid,
        change={"reason": "participant devient indisponible", "failedTaskId": "t1"},
    )
    p = r["payload"]
    assert p.get("mode") == "replan"
    assert p.get("neverContinueBlindly") is True
    assert p.get("replaces") == pid


def test_sensitive_needs_confirmation():
    r = dr.reason(
        user_id="e29_sens",
        text="Supprimer tous les messages de la conversation",
        depth="critical",
    )
    p = r["payload"]
    assert p.get("needsUserConfirmation") is True or p.get("sensitive") is True
    assert p.get("neverAutoExecute") is True


def test_privacy_funet_state_isolation():
    r = dr.reason(
        user_id="e29_own",
        text="Organiser une Fusion",
        funet_state={"userId": "other", "secret": "leak"},
        context={"preferredTime": "12h"},
    )
    assert r.get("success") is False or (r.get("payload") or {}).get("denied") is True


def test_strategies_endpoint():
    r = dr.strategies(
        user_id="e29_str",
        text="Comparer les approches pour publier une vidéo",
    )
    assert r["payload"].get("mode") == "strategies"
    assert r["payload"].get("needsUserChoice") is True


def test_assist_routes():
    a = dr.assist(user_id="e29_a1", text="Ouvre mon profil")
    assert (a["payload"] or {}).get("fastPath") is True or a["payload"].get("depth") == "simple"
    b = dr.assist(
        user_id="e29_a2",
        text="Que se passe-t-il si je choisis cette solution pour la Fusion ?",
    )
    assert b["payload"].get("mode") == "what_if"


def test_latency():
    t0 = time.perf_counter()
    r = dr.reason(user_id="e29_lat", text="Ouvre mon profil")
    assert (time.perf_counter() - t0) * 1000 < 900
    assert (r.get("latencyMs") or 0) < 900


def test_regression_world_model_still_registered():
    from app.services.engine_registry import personal_world_model_engine as wm

    s = wm.status(user_id="e29_reg")
    assert s["payload"].get("notSecondMemory") is True


def test_regression_predictive_still_registered():
    from app.services.engine_registry import predictive_intelligence_engine as pred

    s = pred.status(user_id="e29_reg2")
    assert s["payload"].get("composesCommandPrediction") is True or s.get("success")
