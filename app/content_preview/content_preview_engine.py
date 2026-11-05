"""Publication Content Preview — Tendances / FUNET content understanding.

Session context only (no permanent Memory write).
Analyzes provided metadata + caption — does not invent pixels or sources.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from threading import Lock
from typing import Any


@dataclass
class ContentInsightRequest:
    publication_id: str
    content_type: str = "publication"
    caption: str = ""
    author_id: str = ""
    author_name: str = ""
    media_url: str | None = None
    topic_title: str | None = None
    recommendation_reason: str | None = None
    source: str | None = None
    language: str = "FR"
    user_id: str = "local"
    requested_depth: str = "standard"


@dataclass
class ContentInsightResult:
    summary: str
    content_understanding: str
    author_context: str
    source_context: str
    detected_elements: list[str] = field(default_factory=list)
    uncertainty: list[str] = field(default_factory=list)
    suggested_questions: list[str] = field(default_factory=list)
    conversation_context_id: str = ""
    content_type: str = "publication"
    publication_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ContentFollowUpRequest:
    conversation_context_id: str
    question: str
    user_id: str = "local"


@dataclass
class ContentFollowUpResult:
    answer: str
    conversation_context_id: str
    used_context: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class _SessionContext:
    result: ContentInsightResult
    request: ContentInsightRequest
    turns: list[tuple[str, str]] = field(default_factory=list)


class ContentPreviewEngine:
    """Metadata-grounded content understanding + follow-up Q&A."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._sessions: dict[str, _SessionContext] = {}

    def analyze(self, request: ContentInsightRequest) -> ContentInsightResult:
        caption = (request.caption or "").strip()
        author = (request.author_name or "").strip() or "Auteur inconnu"
        ctype = (request.content_type or "publication").lower()
        type_label = {
            "photo": "une photo",
            "video": "une vidéo",
            "live": "un live",
            "fuwrite": "un FuTexte",
            "account": "une publication de compte",
        }.get(ctype, "une publication")

        uncertainty: list[str] = []
        elements: list[str] = []

        if caption:
            summary = (
                f"Cette publication montre {type_label} accompagné(e) du message : "
                f"« {caption} »."
            )
            understanding = (
                f"Le sujet principal semble être lié à « {caption} ». "
                f"Le type de contenu déclaré est {ctype}."
            )
            elements.append(f"Légende / texte : {caption}")
        else:
            summary = (
                f"Cette publication présente {type_label} "
                "sans légende textuelle fournie."
            )
            understanding = (
                "Le sujet textuel n'est pas disponible dans les métadonnées. "
                "Seules les informations déclarées (type, auteur) sont utilisables."
            )
            uncertainty.append(
                "Aucune légende n'est disponible — le résumé textuel reste limité."
            )

        if request.topic_title:
            elements.append(f"Tendance associée : {request.topic_title}")
            understanding += (
                f" Elle apparaît dans la tendance « {request.topic_title} »."
            )

        if request.recommendation_reason:
            elements.append(f"Raison affichée : {request.recommendation_reason}")

        if request.media_url:
            elements.append("Média associé présent (URL fournie).")
            if ctype in ("photo", "video", "live"):
                uncertainty.append(
                    "Aucune analyse visuelle pixel par pixel n'a été exécutée ici — "
                    "seules les métadonnées et le texte fournis sont utilisés."
                )
        elif ctype in ("photo", "video", "live"):
            uncertainty.append(
                "URL média absente — les éléments visuels ne peuvent pas être décrits."
            )

        author_context = (
            f"Auteur affiché : {author}"
            + (f" (@{request.author_id})" if request.author_id else "")
            + ". Informations limitées au profil public fourni par la publication."
        )
        if not (request.author_name or "").strip():
            uncertainty.append("Le nom d'auteur n'est pas clairement fourni.")

        if request.source and str(request.source).strip():
            source_context = f"Source déclarée : {str(request.source).strip()}"
            elements.append(source_context)
        else:
            source_context = "Origine non déterminée"
            uncertainty.append(
                "L'origine / la source externe n'est pas clairement identifiable "
                "dans les données de la publication."
            )

        suggested = [
            "Peux-tu m'expliquer cette publication ?",
            "Donne-moi plus de contexte",
            "Qu'est-ce qui est important ici ?",
            "Qui est l'auteur ?",
            "Quelle est l'origine de cette information ?",
        ]

        conv_id = f"cp-{uuid.uuid4().hex[:12]}"
        result = ContentInsightResult(
            summary=summary,
            content_understanding=understanding,
            author_context=author_context,
            source_context=source_context,
            detected_elements=elements,
            uncertainty=uncertainty,
            suggested_questions=suggested,
            conversation_context_id=conv_id,
            content_type=ctype,
            publication_id=request.publication_id,
        )
        with self._lock:
            self._sessions[conv_id] = _SessionContext(result=result, request=request)
        return result

    def follow_up(self, request: ContentFollowUpRequest) -> ContentFollowUpResult:
        q = (request.question or "").strip()
        with self._lock:
            session = self._sessions.get(request.conversation_context_id)

        if session is None:
            return ContentFollowUpResult(
                answer=(
                    "Je n'ai plus le contexte de cette publication. "
                    "Rouvre l'Aperçu IA pour continuer."
                ),
                conversation_context_id=request.conversation_context_id,
                used_context=False,
            )

        if not q:
            return ContentFollowUpResult(
                answer="Écris une question sur cette publication.",
                conversation_context_id=request.conversation_context_id,
                used_context=True,
            )

        r = session.result
        req = session.request
        lower = q.lower()

        if any(k in lower for k in ("auteur", "qui", "personne", "créateur")):
            answer = (
                f"{r.author_context} "
                "Je ne dispose pas d'autres informations privées sur cette personne."
            )
        elif any(k in lower for k in ("origine", "source", "d'où", "provenance")):
            if r.source_context.startswith("Source"):
                answer = f"{r.source_context}."
            else:
                answer = (
                    "L'origine n'est pas clairement identifiable dans cette "
                    "publication. Je ne peux pas inventer une source."
                )
        elif any(k in lower for k in ("important", "éléments", "clé")):
            if r.detected_elements:
                bullets = "\n".join(f"• {e}" for e in r.detected_elements)
                answer = f"Éléments importants disponibles :\n{bullets}"
            else:
                answer = "Aucun élément important supplémentaire n'est disponible."
        elif any(
            k in lower for k in ("pourquoi", "contexte", "expliquer", "simplement")
        ):
            parts = [r.summary, r.content_understanding]
            if r.uncertainty:
                parts.append("Incertitudes : " + " ".join(r.uncertainty))
            answer = "\n\n".join(parts)
        elif any(
            k in lower for k in ("cette publication", "ce contenu", "ici", "montre")
        ):
            answer = f"{r.summary} {r.content_understanding}"
        else:
            answer = (
                f"À propos de cette publication ({req.content_type}) : "
                f"{r.summary} {r.content_understanding} "
                f"Auteur : {req.author_name or 'non déterminé'}. "
                f"{r.source_context}."
            )
            if r.uncertainty:
                answer += " Note : " + r.uncertainty[0]

        with self._lock:
            session.turns.append((q, answer))

        return ContentFollowUpResult(
            answer=answer.strip(),
            conversation_context_id=request.conversation_context_id,
            used_context=True,
        )
