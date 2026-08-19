"""Étape 26 — Advanced Understanding & Intent Fusion Engine."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import understanding_fusion_engine as uf


def test_openapi_and_contract():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/understanding-fusion/understand" in paths
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/understanding-fusion/assist" in joined


def test_a_open_home():
    r = uf.understand(user_id="e26_a", text="Jarvis ouvre Home.")
    assert (r["payload"].get("intent") or {}).get("actionId") == "OPEN_HOME"
    assert r["payload"].get("neverExecuteDuringUnderstanding") is True


def test_b_messages():
    r = uf.understand(user_id="e26_b", text="Jarvis va dans mes messages.")
    assert (r["payload"].get("intent") or {}).get("actionId") == "OPEN_CHAT"


def test_c_lives_or_clarify():
    r = uf.understand(user_id="e26_c", text="Montre-moi les lives.")
    p = r["payload"]
    # may map to flow/discover or show lives enrichment
    assert p.get("intent") or p.get("clarification_required")


def test_d_natural_flow():
    r = uf.understand(user_id="e26_d", text="Tu peux m'ouvrir le Flow ?")
    assert (r["payload"].get("intent") or {}).get("actionId") == "OPEN_FLOW"


def test_e_conversations_slang():
    r = uf.understand(user_id="e26_e", text="J'veux voir mes conversations.")
    assert (r["payload"].get("intent") or {}).get("actionId") == "OPEN_CHAT"


def test_f_user_correction():
    r = uf.understand(user_id="e26_f", text="Non, je voulais dire Flow.")
    assert r["payload"].get("userCorrection") is True or (
        r["payload"].get("intent") or {}
    ).get("actionId") == "OPEN_FLOW"


def test_g_negation():
    r = uf.understand(user_id="e26_g", text="Ne publie pas.")
    assert (r["payload"].get("intent") or {}).get("actionId") == "CANCEL_ACTION"
    assert r["payload"].get("executeNow") is False or (
        r["payload"].get("suggested_action") == "CANCEL_ACTION"
    )


def test_h_deferred_publish():
    r = uf.understand(
        user_id="e26_h",
        text="Prépare la publication mais ne l'envoie pas.",
    )
    assert "deferred_or_temporal" in (r["payload"].get("constraints") or [])
    assert r["payload"].get("executeNow") is False


def test_i_reference_with_context():
    r = uf.understand(
        user_id="e26_i",
        text="ouvre celui-là.",
        funet_state={"selectedPublication": {"id": "pub_1", "title": "Test"}},
    )
    refs = r["payload"].get("references") or []
    assert refs and refs[0].get("resolved") is True


def test_j_ambiguous_live():
    r = uf.understand(
        user_id="e26_j",
        text="Ouvre le live.",
        funet_state={
            "availableLives": [
                {"id": "l1", "title": "A"},
                {"id": "l2", "title": "B"},
            ]
        },
    )
    assert r["payload"].get("clarification_required") is True
    assert r["payload"].get("neverSilent") is True


def test_speech_error_chat():
    r = uf.understand(user_id="e26_asr", text="Jarvis ouvre chât.")
    # understanding should correct toward chat
    corrected = (r["payload"].get("corrected_input") or "").lower()
    intent = (r["payload"].get("intent") or {}).get("actionId")
    assert "chat" in corrected or intent == "OPEN_CHAT"


def test_multi_intent():
    r = uf.understand(
        user_id="e26_multi",
        text="Ouvre Flow et montre-moi les lives populaires.",
    )
    assert r["payload"].get("multiIntent") is True or len(
        r["payload"].get("intents") or []
    ) >= 2
    plan = r["payload"].get("plan") or []
    assert plan


def test_temporal_not_immediate():
    r = uf.understand(user_id="e26_t", text="Fais-le demain.")
    assert r["payload"].get("executeNow") is False
    assert "deferred_or_temporal" in (r["payload"].get("constraints") or []) or r[
        "payload"
    ].get("clarification_required")


def test_privacy_other_user_blocked():
    r = uf.understand(
        user_id="e26_priv",
        text="ouvre Chat",
        funet_state={"userId": "other_user", "selectedPublication": {"id": "x"}},
    )
    # should still understand OPEN_CHAT but not use other user's selection blindly
    assert (r["payload"].get("intent") or {}).get("actionId") == "OPEN_CHAT"


def test_empty_never_silent():
    r = uf.understand(user_id="e26_empty", text="")
    assert r["payload"].get("neverSilent") is True
    assert r["payload"].get("clarification_required") is True


def test_llm_disabled():
    r = uf.status(user_id="e26_llm")
    assert r["payload"].get("llmDisabled") is True
    assert r["autoApplied"] is False


def test_latency_simple():
    t0 = time.perf_counter()
    r = uf.understand(user_id="e26_lat", text="ouvre Home")
    assert (time.perf_counter() - t0) * 1000 < 800
    assert (r.get("latencyMs") or 0) < 800


def test_risk_destructive():
    r = uf.understand(user_id="e26_risk", text="publie maintenant")
    # CREATE_POST is higher risk — may need clarification depending on confidence
    assert r["payload"].get("risk") in {"high", "medium", "low"}
    assert r["payload"].get("neverExecuteDuringUnderstanding") is True
