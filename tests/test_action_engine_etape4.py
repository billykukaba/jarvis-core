"""Étape 4 — Advanced Action Engine."""

from __future__ import annotations

from app.action_engine.catalog import ActionCatalog
from app.action_engine.engine import AdvancedActionEngine
from app.action_engine.funet_registration import register_funet_actions
from app.jarvis_command.command_engine import process_funet_command
from app.main import create_app
from app.public_api.schemas import PUBLIC_ACTIONS, PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import advanced_action_engine


def test_openapi_exposes_action_routes():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/actions/catalog" in paths
    assert "/v1/jarvis/actions/resolve" in paths
    assert "/v1/jarvis/actions/result" in paths


def test_public_contract_lists_action_endpoints():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "GET /v1/jarvis/actions/catalog" in joined
    assert "POST /v1/jarvis/actions/resolve" in joined
    for action in (
        "GO_BACK",
        "CANCEL_ACTION",
        "OPEN_NOTIFICATIONS",
        "OPEN_SETTINGS",
        "LOGOUT",
    ):
        assert action in PUBLIC_ACTIONS


def test_catalog_registration_extensible():
    catalog = ActionCatalog()
    count = register_funet_actions(catalog)
    assert count >= 12
    ids = set(catalog.ids())
    assert "OPEN_HOME" in ids
    assert "GO_BACK" in ids
    assert "LOGOUT" in ids
    # Extensibility: register without touching engine
    from app.action_engine.schemas import ActionCategory, ActionSpec

    catalog.register(
        ActionSpec(
            id="OPEN_STORE",
            name="Store",
            description="Future store",
            category=ActionCategory.navigation,
            confirm_message="J'ouvre le Store.",
        )
    )
    assert catalog.get("OPEN_STORE") is not None


def test_command_facade_still_opens_home_chat_flow():
    assert process_funet_command(user_id="u", text="ouvre home")["action"] == "OPEN_HOME"
    assert process_funet_command(user_id="u", text="ouvre chat")["action"] == "OPEN_CHAT"
    assert process_funet_command(user_id="u", text="ouvre flow")["action"] == "OPEN_FLOW"


def test_publish_requires_confirmation():
    result = process_funet_command(user_id="u", text="publie Bonjour FUNET")
    assert result["action"] == "CREATE_POST"
    assert result["requires_confirmation"] is True
    assert result["payload"]["text"]


def test_go_back_and_cancel():
    back = advanced_action_engine.resolve_utterance(user_id="u", text="retour arrière")
    assert back["action"] == "GO_BACK"
    assert back["message"]

    cancel = advanced_action_engine.resolve_utterance(user_id="u", text="annule")
    assert cancel["action"] == "CANCEL_ACTION"
    assert cancel["message"]


def test_logout_requires_confirmation():
    result = advanced_action_engine.resolve_utterance(user_id="u", text="déconnexion")
    assert result["action"] == "LOGOUT"
    assert result["requires_confirmation"] is True
    assert result["message"]


def test_direct_resolve_by_id():
    result = advanced_action_engine.resolve_direct(
        user_id="u",
        action_id="OPEN_ME",
    )
    assert result["action"] == "OPEN_ME"
    assert result["success"] is True


def test_host_failure_never_silent():
    result = advanced_action_engine.report_result(
        user_id="u",
        action_id="OPEN_CHAT",
        success=False,
        error_code="HOST_FAILED",
        detail=None,
    )
    assert result["action"] == "CLARIFY"
    assert result["message"]
    assert result["payload"].get("retryable") is True


def test_ambiguous_never_random():
    # Incomplete open still clarifies
    result = process_funet_command(user_id="u", text="ouvre")
    assert result["action"] == "CLARIFY"
    assert result["message"]


def test_rapid_successive_actions_stable():
    phrases = [
        "ouvre home",
        "ouvre flow",
        "ouvre chat",
        "ouvre moi",
        "retour",
        "annule",
    ]
    for phrase in phrases:
        result = advanced_action_engine.resolve_utterance(user_id="rapid", text=phrase)
        assert result["message"]
        assert result["action"] != ""
        assert result.get("latencyMs", 0) < 500


def test_list_catalog_has_categories():
    items = advanced_action_engine.list_catalog()
    cats = {i["category"] for i in items}
    assert "home" in cats or "navigation" in cats
    assert "messaging" in cats
    assert any(i["id"] == "SEARCH_USER" for i in items)
