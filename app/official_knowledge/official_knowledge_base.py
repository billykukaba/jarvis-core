"""Official public knowledge base for FUNET, JARVIS, and founders (Bible Tome 1)."""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

logger = logging.getLogger(__name__)


def _default_storage_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "official_company_knowledge.json"


def _default_history_path() -> Path:
    return (
        Path(__file__).resolve().parents[2]
        / "data"
        / "knowledge"
        / "public"
        / "funet_history.json"
    )


def _default_vision_path() -> Path:
    return (
        Path(__file__).resolve().parents[2]
        / "data"
        / "knowledge"
        / "public"
        / "tome_4_vision_philosophie.json"
    )


_DEFAULT_OFFICIAL_KNOWLEDGE: dict[str, Any] = {
    "meta": {
        "id": "official_company_knowledge",
        "bible_tome": "tome_1",
        "version": 1,
    },
    "rules": {
        "unknown_or_private_reply": (
            "Désolé, cette information n'est actuellement pas rendue publique."
        ),
    },
    "company": {
        "official_name": "FUNET",
        "description": (
            "FUNET (Fusion Internet) est une plateforme sociale nouvelle génération "
            "conçue par Billy et Neville Kukaba."
        ),
        "mission": (
            "Créer une expérience sociale intelligente, immersive et humaine, "
            "assistée par JARVIS."
        ),
        "vision": (
            "Devenir la référence mondiale d'un internet social intelligent "
            "où la voix et l'IA améliorent chaque interaction."
        ),
        "country": "République Démocratique du Congo",
        "city": "Kinshasa",
    },
    "products": {
        "funet": {
            "description": (
                "FUNET signifie Fusion Internet : un réseau social moderne "
                "centré sur la connexion humaine et l'intelligence."
            ),
        },
        "jarvis": {
            "description": (
                "JARVIS est l'assistant intelligent intégré à FUNET."
            ),
            "helps_with": [
                "naviguer dans FUNET",
                "créer du contenu",
                "répondre aux questions",
                "automatiser des actions",
            ],
        },
    },
    "founders": {
        "summary": (
            "FUNET a été créé par Billy Kukaba et Neville Kukaba, "
            "frères nés en avril 2008 à Kinshasa."
        ),
        "billy_kukaba": {
            "presentation": (
                "Billy Kukaba est cofondateur et CEO de FUNET."
            ),
        },
        "neville_kukaba": {
            "presentation": (
                "Neville Kukaba est cofondateur et CTO de FUNET."
            ),
        },
    },
    "faq": [
        {
            "id": "funet_what",
            "triggers": [
                "c est quoi funet",
                "quest ce que funet",
                "qu est ce que funet",
                "funet signifie",
            ],
            "answer": (
                "FUNET signifie Fusion Internet : une plateforme sociale "
                "nouvelle génération assistée par JARVIS."
            ),
        },
        {
            "id": "founders_who",
            "triggers": [
                "qui a cree funet",
                "qui a créé funet",
                "fondateurs de funet",
            ],
            "answer": (
                "FUNET a été créé par Billy Kukaba et Neville Kukaba, "
                "nés en avril 2008."
            ),
        },
    ],
    "private_topics": [
        {
            "id": "founders_fortune",
            "triggers": [
                "fortune des fondateurs",
                "combien valent billy",
                "richesse des fondateurs",
            ],
            "reply": (
                "Les informations concernant la fortune des fondateurs "
                "de FUNET ne sont pas rendues publiques."
            ),
        },
    ],
}

_DEFAULT_VISION_KNOWLEDGE: dict[str, Any] = {
    "title": "Vision et Philosophie de JARVIS",
    "meta": {
        "id": "tome_4_vision_philosophie",
        "bible_tome": "tome_4",
    },
    "qa": [
        {
            "id": "jarvis_vision",
            "triggers": [
                "vision de jarvis",
                "philosophie de jarvis",
                "quelle est la vision de jarvis",
            ],
            "answer": (
                "JARVIS vise à devenir un compagnon intelligent, utile et "
                "respectueux, intégré à FUNET pour aider sans remplacer l'humain."
            ),
        },
    ],
}

_DEFAULT_HISTORY_KNOWLEDGE: dict[str, Any] = {
    "meta": {
        "id": "funet_history_public",
        "bible_tome": "tome_2_histoire_funet",
    },
    "qa": [
        {
            "id": "funet_history",
            "triggers": [
                "histoire de funet",
                "quand funet a ete cree",
                "quand funet a été créé",
            ],
            "answer": (
                "FUNET (Fusion Internet) a été conçu à Kinshasa (Kinkole / Masina) "
                "et lancé autour de décembre 2025, avec JARVIS comme assistant intégré."
            ),
        },
    ],
}


def normalize_text(value: str) -> str:
    """Lowercase, strip accents, collapse whitespace for matching."""
    lowered = value.strip().lower()
    decomposed = unicodedata.normalize("NFD", lowered)
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    cleaned = re.sub(r"[^\w\s]", " ", without_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


@dataclass(frozen=True)
class OfficialKnowledgeHit:
    topic_id: str
    answer: str
    is_private: bool
    source: str = "official_company_knowledge"


class OfficialKnowledgeBase:
    """Structured official facts Jarvis must consult before answering company questions."""

    COMPANY_SIGNALS = (
        "funet",
        "jarvis",
        "billy",
        "neville",
        "kukaba",
        "fondateur",
        "fondateurs",
        "kinshasa",
        "masina",
        "kinkole",
    )

    RETIRED_ENTITY_SIGNALS = (
        "nova tech",
        "novatech",
        "nova-tech",
    )

    def __init__(
        self,
        storage_path: Path | None = None,
        history_path: Path | None = None,
        vision_path: Path | None = None,
    ) -> None:
        self._storage_path = storage_path or _default_storage_path()
        self._history_path = history_path or _default_history_path()
        self._vision_path = vision_path or _default_vision_path()
        self._lock = Lock()
        self._data: dict[str, Any] = {}
        self._history: dict[str, Any] = {}
        self._vision: dict[str, Any] = {}
        self.reload()

    @property
    def storage_path(self) -> Path:
        return self._storage_path

    @property
    def history_path(self) -> Path:
        return self._history_path

    @property
    def vision_path(self) -> Path:
        return self._vision_path

    def reload(self) -> dict[str, Any]:
        with self._lock:
            self._data = self._load_json_object(
                self._storage_path,
                label="official company knowledge",
                default=_DEFAULT_OFFICIAL_KNOWLEDGE,
                required=True,
            )
            self._history = self._load_json_object(
                self._history_path,
                label="FUNET history knowledge",
                default=_DEFAULT_HISTORY_KNOWLEDGE,
                required=False,
            )
            self._vision = self._load_json_object(
                self._vision_path,
                label="JARVIS vision knowledge",
                default=_DEFAULT_VISION_KNOWLEDGE,
                required=False,
            )
            return dict(self._data)

    def _load_json_object(
        self,
        path: Path,
        *,
        label: str,
        default: dict[str, Any],
        required: bool,
    ) -> dict[str, Any]:
        """Load a JSON object safely; recreate defaults if missing/empty/invalid."""
        try:
            if not path.exists() or path.stat().st_size == 0:
                logger.warning(
                    "%s missing or empty at %s — writing default document",
                    label,
                    path,
                )
                self._write_json_object(path, default)
                return json.loads(json.dumps(default))

            with path.open("r", encoding="utf-8") as file:
                raw = json.load(file)

            if not isinstance(raw, dict):
                logger.warning(
                    "%s root is not an object at %s — rewriting default",
                    label,
                    path,
                )
                self._write_json_object(path, default)
                return json.loads(json.dumps(default))

            return raw
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            logger.error(
                "Failed to load %s from %s (%s) — rewriting default",
                label,
                path,
                exc,
            )
            try:
                self._write_json_object(path, default)
            except OSError as write_exc:
                logger.error(
                    "Could not rewrite %s at %s (%s) — using in-memory default",
                    label,
                    path,
                    write_exc,
                )
            return json.loads(json.dumps(default))

    @staticmethod
    def _write_json_object(path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)

    def get_document(self) -> dict[str, Any]:
        with self._lock:
            doc = json.loads(json.dumps(self._data))
            if self._history:
                doc["funet_history"] = json.loads(json.dumps(self._history))
            if self._vision:
                doc["jarvis_vision_philosophie"] = json.loads(json.dumps(self._vision))
            return doc

    def get_history_document(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self._history))

    def get_vision_document(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self._vision))

    def unknown_reply(self) -> str:
        with self._lock:
            rules = self._data.get("rules", {})
            return str(
                rules.get(
                    "unknown_or_private_reply",
                    "Désolé, cette information n'est actuellement pas rendue publique.",
                )
            )

    def is_company_related(self, question: str) -> bool:
        normalized = normalize_text(question)
        return any(signal in normalized for signal in self.COMPANY_SIGNALS)

    def _mentions_retired_entity(self, normalized: str) -> bool:
        return any(signal in normalized for signal in self.RETIRED_ENTITY_SIGNALS)

    def query(self, question: str) -> OfficialKnowledgeHit | None:
        text = question.strip()
        if not text:
            return None

        normalized = normalize_text(text)

        if self._mentions_retired_entity(normalized):
            return OfficialKnowledgeHit(
                topic_id="retired_entity_unknown",
                answer=self.unknown_reply(),
                is_private=True,
            )

        private_hit = self._match_private(normalized)
        if private_hit is not None:
            return private_hit

        history_hit = self._match_history(normalized)
        if history_hit is not None:
            return history_hit

        vision_hit = self._match_vision(normalized)
        if vision_hit is not None:
            return vision_hit

        faq_hit = self._match_faq(normalized)
        if faq_hit is not None:
            return faq_hit

        structured_hit = self._match_structured(normalized)
        if structured_hit is not None:
            return structured_hit

        if self.is_company_related(text):
            return OfficialKnowledgeHit(
                topic_id="unknown_or_private",
                answer=self.unknown_reply(),
                is_private=True,
            )

        return None

    def query_with_context(
        self,
        question: str,
        history: list[dict[str, str]] | None = None,
    ) -> OfficialKnowledgeHit | None:
        hit = self.query(question)
        if hit is not None:
            return hit

        history = history or []
        normalized_q = normalize_text(question)
        follow_up_fortune = any(
            token in normalized_q
            for token in (
                "leur fortune",
                "sa fortune",
                "leur richesse",
                "et leur",
                "et sa fortune",
                "combien ils",
                "combien valent",
            )
        )
        if not follow_up_fortune:
            return None

        joined = normalize_text(
            " ".join(
                str(item.get("content", ""))
                for item in history
                if isinstance(item, dict)
            )
            + " "
            + question
        )
        if any(
            name in joined
            for name in ("billy", "neville", "fondateur", "kukaba", "funet")
        ):
            return OfficialKnowledgeHit(
                topic_id="founders_fortune",
                answer=(
                    "Les informations concernant la fortune des fondateurs "
                    "de FUNET ne sont pas rendues publiques."
                ),
                is_private=True,
            )
        return None

    def answer_or_none(self, question: str) -> str | None:
        hit = self.query(question)
        return None if hit is None else hit.answer

    def _match_history(self, normalized: str) -> OfficialKnowledgeHit | None:
        with self._lock:
            qa_items = list(self._history.get("qa", []))

        best: OfficialKnowledgeHit | None = None
        best_score = 0
        for item in qa_items:
            for trigger in item.get("triggers", []):
                t = normalize_text(str(trigger))
                if t and t in normalized and len(t) > best_score:
                    best_score = len(t)
                    best = OfficialKnowledgeHit(
                        topic_id=f"funet_history.{item.get('id', 'qa')}",
                        answer=str(item.get("answer", "")),
                        is_private=False,
                        source="funet_history",
                    )
        return best

    def _match_vision(self, normalized: str) -> OfficialKnowledgeHit | None:
        with self._lock:
            qa_items = list(self._vision.get("qa", []))

        best: OfficialKnowledgeHit | None = None
        best_score = 0
        for item in qa_items:
            for trigger in item.get("triggers", []):
                t = normalize_text(str(trigger))
                if t and t in normalized and len(t) > best_score:
                    best_score = len(t)
                    best = OfficialKnowledgeHit(
                        topic_id=f"tome_4_vision.{item.get('id', 'qa')}",
                        answer=str(item.get("answer", "")),
                        is_private=False,
                        source="tome_4_vision_philosophie",
                    )
        return best

    def _match_private(self, normalized: str) -> OfficialKnowledgeHit | None:
        with self._lock:
            topics = list(self._data.get("private_topics", []))

        best: OfficialKnowledgeHit | None = None
        best_score = 0
        for topic in topics:
            for trigger in topic.get("triggers", []):
                t = normalize_text(str(trigger))
                if t and t in normalized and len(t) > best_score:
                    best_score = len(t)
                    best = OfficialKnowledgeHit(
                        topic_id=str(topic.get("id", "private")),
                        answer=str(topic.get("reply", self.unknown_reply())),
                        is_private=True,
                    )
        return best

    def _match_faq(self, normalized: str) -> OfficialKnowledgeHit | None:
        with self._lock:
            faqs = list(self._data.get("faq", []))

        best: OfficialKnowledgeHit | None = None
        best_score = 0
        for item in faqs:
            for trigger in item.get("triggers", []):
                t = normalize_text(str(trigger))
                if t and t in normalized and len(t) > best_score:
                    best_score = len(t)
                    best = OfficialKnowledgeHit(
                        topic_id=str(item.get("id", "faq")),
                        answer=str(item.get("answer", "")),
                        is_private=False,
                    )
        return best

    def _match_structured(self, normalized: str) -> OfficialKnowledgeHit | None:
        with self._lock:
            company = dict(self._data.get("company", {}))
            products = dict(self._data.get("products", {}))
            founders = dict(self._data.get("founders", {}))

        funet = dict(products.get("funet", {}))
        jarvis = dict(products.get("jarvis", {}))
        billy = dict(founders.get("billy_kukaba", {}))
        neville = dict(founders.get("neville_kukaba", {}))

        if self._mentions(normalized, ("mission",)) and self._mentions(
            normalized, ("funet", "entreprise", "societe", "société")
        ):
            return OfficialKnowledgeHit(
                topic_id="company.mission",
                answer=f"La mission de FUNET est : {company.get('mission', '')}",
                is_private=False,
            )

        if self._mentions(normalized, ("vision",)) and self._mentions(
            normalized, ("funet", "entreprise", "societe", "société")
        ):
            return OfficialKnowledgeHit(
                topic_id="company.vision",
                answer=f"La vision de FUNET est : {company.get('vision', '')}",
                is_private=False,
            )

        if self._mentions(
            normalized, ("localisation", "ou se trouve", "où se trouve", "pays", "ville")
        ) and self._mentions(normalized, ("funet", "entreprise")):
            return OfficialKnowledgeHit(
                topic_id="company.location",
                answer=(
                    f"{company.get('official_name', 'FUNET')} est basée en "
                    f"{company.get('country', '')}, à {company.get('city', '')}."
                ),
                is_private=False,
            )

        if "funet" in normalized and self._mentions(
            normalized, ("signifie", "signification", "c est quoi", "quest ce", "qu est ce")
        ):
            return OfficialKnowledgeHit(
                topic_id="products.funet",
                answer=str(funet.get("description", "")),
                is_private=False,
            )

        if "jarvis" in normalized and self._mentions(
            normalized, ("qui", "c est quoi", "quest ce", "qu est ce", "mission", "role", "rôle")
        ):
            helps = ", ".join(jarvis.get("helps_with", []))
            answer = str(jarvis.get("description", ""))
            if helps:
                answer = f"{answer} JARVIS aide les utilisateurs à {helps}."
            return OfficialKnowledgeHit(
                topic_id="products.jarvis",
                answer=answer,
                is_private=False,
            )

        if self._mentions(normalized, ("billy",)) and self._mentions(
            normalized, ("qui", "ceo", "present", "présenta")
        ):
            return OfficialKnowledgeHit(
                topic_id="founders.billy_kukaba",
                answer=str(billy.get("presentation", "")),
                is_private=False,
            )

        if self._mentions(normalized, ("neville",)) and self._mentions(
            normalized, ("qui", "cto", "present", "présenta")
        ):
            return OfficialKnowledgeHit(
                topic_id="founders.neville_kukaba",
                answer=str(neville.get("presentation", "")),
                is_private=False,
            )

        if self._mentions(normalized, ("fondateur", "fondateurs", "createur", "créateur")):
            return OfficialKnowledgeHit(
                topic_id="founders.summary",
                answer=str(founders.get("summary", "")),
                is_private=False,
            )

        if self._mentions(normalized, ("funet",)) and self._mentions(
            normalized, ("c est quoi", "quest ce", "qu est ce", "qui est", "entreprise")
        ):
            return OfficialKnowledgeHit(
                topic_id="company.description",
                answer=str(company.get("description", "")),
                is_private=False,
            )

        return None

    @staticmethod
    def _mentions(normalized: str, tokens: tuple[str, ...]) -> bool:
        return any(normalize_text(token) in normalized for token in tokens)
