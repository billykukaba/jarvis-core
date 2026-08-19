"""Étape 3 — extended natural formulations + clarify / never silent."""

from app.jarvis_command.command_engine import process_funet_command


def test_natural_chat_phrases():
    phrases = [
        "ouvre le chat",
        "va dans le chat",
        "je veux envoyer un message",
        "montre mes messages",
        "discussion",
        "affiche la messagerie",
    ]
    for phrase in phrases:
        result = process_funet_command(user_id="u", text=phrase)
        assert result["action"] == "OPEN_CHAT", phrase


def test_natural_home_phrases():
    phrases = [
        "ouvre home",
        "retourne à l'accueil",
        "va à l'accueil",
        "page principale",
    ]
    for phrase in phrases:
        result = process_funet_command(user_id="u", text=phrase)
        assert result["action"] == "OPEN_HOME", (phrase, result)


def test_natural_flow_phrases():
    phrases = [
        "ouvre flow",
        "montre les vidéos",
        "lance flow",
        "vidéos courtes",
    ]
    for phrase in phrases:
        result = process_funet_command(user_id="u", text=phrase)
        assert result["action"] == "OPEN_FLOW", (phrase, result)


def test_asr_noise_tolerance():
    result = process_funet_command(
        user_id="u",
        text="hum euh ouvre  le   chat  ",
    )
    assert result["action"] == "OPEN_CHAT"


def test_publish_without_text_clarifies():
    result = process_funet_command(user_id="u", text="publie")
    assert result["action"] == "CLARIFY"
    assert result["success"] is True
    assert result["message"]


def test_search_without_query_clarifies():
    result = process_funet_command(user_id="u", text="cherche")
    assert result["action"] == "CLARIFY"
    assert "chercher" in result["message"].lower() or "qui" in result["message"].lower()


def test_empty_utterance_never_silent():
    result = process_funet_command(user_id="u", text="   ")
    assert result["action"] == "CLARIFY"
    assert len(result["message"]) > 0


def test_unknown_never_silent():
    result = process_funet_command(user_id="u", text="Jarvis danse la salsa")
    # Étape 13: unmatched → spoken CLARIFY (never silent)
    assert result["action"] in {"UNKNOWN", "CLARIFY"}
    assert len(result["message"]) > 0
    assert result.get("success") is not None
