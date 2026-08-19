from app.jarvis_command.command_engine import process_funet_command

OPEN_HOME_VARIANTS = [
    "Jarvis ouvre Home",
    "va à l'accueil",
    "montre-moi l'accueil",
    "retourne à Home",
    "ouvre la page principale",
]

OPEN_CHAT_VARIANTS = [
    "Jarvis ouvre Chat",
    "ouvre mes messages",
    "va dans la messagerie",
    "montre mes conversations",
    "ouvre le chat",
]

OPEN_FLOW_VARIANTS = [
    "Jarvis ouvre Flow",
    "ouvre les vidéos",
    "montre les vidéos courtes",
    "va dans Flow",
    "lance Flow",
]

OPEN_DISCOVER_VARIANTS = [
    "Jarvis ouvre Découvrir",
    "ouvre découvrir",
    "va à découvrir",
    "montre-moi découvrir",
    "ouvre tendance",
    "va dans découvrir",
]

OPEN_FUSION_VARIANTS = [
    "Jarvis ouvre Fusion",
    "ouvre Fusion",
    "va dans Fusion",
    "montre-moi Fusion",
    "lance une Fusion",
]

OPEN_ME_VARIANTS = [
    "Jarvis ouvre Moi",
    "ouvre mon profil",
    "va dans mon profil",
    "montre-moi mon profil",
    "ouvre le profil",
]

CREATE_POST_VARIANTS = [
    ("Jarvis publie : Bonjour FUNET", "Bonjour FUNET"),
    ("publie Bonjour FUNET", "Bonjour FUNET"),
    ("poste Bonjour FUNET", "Bonjour FUNET"),
    ("écris une publication : Bonjour FUNET", "Bonjour FUNET"),
    ("mets en ligne : Bonjour FUNET", "Bonjour FUNET"),
]

SEARCH_USER_VARIANTS = [
    ("Jarvis cherche Billy", "Billy"),
    ("cherche Billy", "Billy"),
    ("trouve Billy", "Billy"),
    ("recherche l'utilisateur Billy", "Billy"),
    ("ouvre la recherche pour Billy", "Billy"),
]


def test_open_home_variants():
    for phrase in OPEN_HOME_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_HOME", phrase


def test_open_chat_variants():
    for phrase in OPEN_CHAT_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_CHAT", phrase


def test_open_flow_variants():
    for phrase in OPEN_FLOW_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_FLOW", phrase


def test_open_discover_variants():
    for phrase in OPEN_DISCOVER_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_DISCOVER", phrase


def test_open_fusion_variants():
    for phrase in OPEN_FUSION_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_FUSION", phrase


def test_open_me_variants():
    for phrase in OPEN_ME_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "OPEN_ME", phrase


def test_create_post_variants():
    for phrase, expected_text in CREATE_POST_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "CREATE_POST", phrase
        assert result["payload"]["text"] == expected_text, phrase


def test_search_user_variants():
    for phrase, expected_query in SEARCH_USER_VARIANTS:
        result = process_funet_command(
            user_id="u1", text=phrase, source="funet_voice"
        )
        assert result["success"] is True, phrase
        assert result["action"] == "SEARCH_USER", phrase
        assert result["payload"]["query"] == expected_query, phrase


def test_unknown_command():
    result = process_funet_command(
        user_id="u1", text="Jarvis fais un café", source="funet_voice"
    )
    # Étape 13: spoken clarification with options (never silent)
    assert result["action"] in {"UNKNOWN", "CLARIFY"}
    assert len(result["message"].strip()) > 0
    assert "compris" in result["message"].lower() or "voulez" in result["message"].lower()
