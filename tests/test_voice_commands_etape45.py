"""Étapes 4–5 — integration / reliability corrections for voice commands."""

from app.jarvis_command.command_engine import process_funet_command


def test_incomplete_open_clarifies():
    result = process_funet_command(user_id="u", text="ouvre")
    assert result["action"] == "CLARIFY"
    assert result["success"] is True
    assert result["message"]


def test_publish_placeholder_asks_content():
    for phrase in (
        "Publie un message",
        "Je veux publier quelque chose",
        "publier",
    ):
        result = process_funet_command(user_id="u", text=phrase)
        assert result["action"] == "CLARIFY", phrase
        assert "publier" in result["message"].lower()


def test_publish_with_real_text():
    result = process_funet_command(user_id="u", text="publie Bonjour FUNET")
    assert result["action"] == "CREATE_POST"
    assert result["payload"]["text"] == "Bonjour FUNET"
    assert "prépare" in result["message"].lower() or "publication" in result["message"].lower()


def test_search_placeholder_opens_or_clarifies():
    result = process_funet_command(user_id="u", text="Cherche un utilisateur")
    assert result["action"] in {"CLARIFY", "SEARCH_USER"}
    assert result["message"]


def test_unknown_never_silent():
    result = process_funet_command(user_id="u", text="xyzabc nonsense")
    # Étape 13: propose clarification instead of silent unknown
    assert result["action"] in {"UNKNOWN", "CLARIFY"}
    assert len(result["message"].strip()) > 0
    assert result.get("payload", {}).get("neverSilent") is not False
