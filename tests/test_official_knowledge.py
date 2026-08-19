from app.official_knowledge.official_knowledge_base import OfficialKnowledgeBase


def test_funet_creation_date():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quand FUNET a-t-il été créé ?")
    assert hit is not None
    assert "décembre 2025" in hit.answer
    assert hit.is_private is False


def test_funet_meaning():
    kb = OfficialKnowledgeBase()
    hit = kb.query("C'est quoi FUNET ?")
    assert hit is not None
    assert "Fusion Internet" in hit.answer
    assert "Nova Tech" not in hit.answer


def test_nova_tech_is_unknown():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qu'est-ce que Nova Tech ?")
    assert hit is not None
    assert hit.is_private is True
    assert "Nova Tech" not in hit.answer


def test_founders_tome_1():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qui a créé FUNET ?")
    assert hit is not None
    assert "Billy Kukaba" in hit.answer
    assert "Neville Kukaba" in hit.answer
    assert "avril 2008" in hit.answer
    assert "Corneille" not in hit.answer
    assert "Ruth" not in hit.answer
    assert "Nova Tech" not in hit.answer


def test_funet_history_tome_2():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quelle est l'histoire de FUNET ?")
    assert hit is not None
    assert hit.source == "funet_history"
    assert "Fusion Internet" in hit.answer
    assert "JARVIS" in hit.answer
    assert "Kinkole" in hit.answer
    assert "Nova Tech" not in hit.answer


def test_why_funet_exists():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Pourquoi FUNET existe ?")
    assert hit is not None
    assert "nouvelle génération" in hit.answer
    assert "Nova Tech" not in hit.answer


def test_funet_vision_from_history():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quelle est la vision de FUNET ?")
    assert hit is not None
    assert "JARVIS" in hit.answer
    assert "voix" in hit.answer.lower() or "intelligence" in hit.answer.lower()
    assert "Nova Tech" not in hit.answer


def test_history_module_loaded():
    kb = OfficialKnowledgeBase()
    history = kb.get_history_document()
    assert history.get("meta", {}).get("bible_tome") == "tome_2_histoire_funet"
    assert "Nova Tech" not in str(history)
    doc = kb.get_document()
    assert "funet_history" in doc


def test_tome_4_vision_loaded():
    kb = OfficialKnowledgeBase()
    vision = kb.get_vision_document()
    assert vision.get("title") == "Vision et Philosophie de JARVIS"
    assert vision.get("classification") == "public"
    assert "Nova Tech" not in str(vision)
    assert "jarvis_vision_philosophie" in kb.get_document()


def test_why_jarvis_exists_tome_4():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Pourquoi JARVIS existe ?")
    assert hit is not None
    assert hit.source == "tome_4_vision_philosophie"
    assert "plus naturelle" in hit.answer
    assert "voix" in hit.answer.lower()
    assert "Nova Tech" not in hit.answer


def test_jarvis_philosophy_tome_4():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quelle est la philosophie de JARVIS ?")
    assert hit is not None
    assert hit.source == "tome_4_vision_philosophie"
    assert "cinq principes" in hit.answer
    assert "vie privée" in hit.answer
    assert "Nova Tech" not in hit.answer


def test_jarvis_vision_tome_4():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quelle est la vision de JARVIS ?")
    assert hit is not None
    assert hit.source == "tome_4_vision_philosophie"
    assert "cerveau cognitif" in hit.answer
    assert "Nova Tech" not in hit.answer


def test_billy_ceo():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qui est Billy ?")
    assert hit is not None
    assert "CEO" in hit.answer
    assert "FUNET" in hit.answer


def test_neville_cto():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qui est Neville ?")
    assert hit is not None
    assert "CTO" in hit.answer
    assert "FUNET" in hit.answer


def test_funet_birth_idea():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Comment est née l'idée de FUNET ?")
    assert hit is not None
    assert "nouvelle génération" in hit.answer
    assert "copie" in hit.answer


def test_founders_message():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quel est le message des fondateurs ?")
    assert hit is not None
    assert "moment parfait" in hit.answer


def test_family_private_not_invented():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qui sont les parents de Billy et Neville ?")
    assert hit is not None
    assert hit.is_private is True
    assert "pas rendue publique" in hit.answer


def test_private_fortune_billy():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Quelle est la fortune de Billy Kukaba ?")
    assert hit is not None
    assert hit.is_private is True


def test_unrelated_question_returns_none():
    kb = OfficialKnowledgeBase()
    assert kb.query("Quelle est la météo aujourd'hui ?") is None


def test_jarvis_identity():
    kb = OfficialKnowledgeBase()
    hit = kb.query("Qui est Jarvis ?")
    assert hit is not None
    assert "cerveau de FUNET" in hit.answer


def test_knowledge_has_no_private_family_facts():
    kb = OfficialKnowledgeBase()
    raw = str(kb.get_document())
    assert "Corneille Kukaba" not in raw
    assert "Ruth Mayele" not in raw
    assert "Nova Tech" not in raw


def test_extensions_ready_for_future():
    kb = OfficialKnowledgeBase()
    doc = kb.get_document()
    assert "extensions" in doc
    for key in (
        "products",
        "employees",
        "features",
        "offices",
        "languages",
        "technologies",
        "funet_versions",
        "public_announcements",
    ):
        assert key in doc["extensions"]
