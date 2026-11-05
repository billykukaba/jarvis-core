"""Specialized Discover agents — one responsibility each.

No DiscoverSuperAgent. Reuses ContentPreviewEngine, RecommendationEngine,
ContextEngine, MemoryEngine via adapters.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.discover_action.schemas import (
    DiscoverAgentKind,
    DiscoverAgentResult,
    DiscoverDataAvailability,
    DiscoverIntentKind,
    DiscoverIntentModel,
    DiscoverPlanStepModel,
    DiscoverSection,
    DiscoverSessionSnapshot,
)
from app.discover_action.session_store import DiscoverSessionStore


def _norm(text: str) -> str:
    t = text.lower().strip().replace("-", " ")
    for a, b in (
        ("é", "e"),
        ("è", "e"),
        ("ê", "e"),
        ("à", "a"),
        ("ù", "u"),
        ("ô", "o"),
        ("ç", "c"),
        ("î", "i"),
        ("ï", "i"),
        ("ü", "u"),
    ):
        t = t.replace(a, b)
    return " ".join(t.split())


# ---------------------------------------------------------------------------
# Intent
# ---------------------------------------------------------------------------


class DiscoverIntentAgent:
    kind = DiscoverAgentKind.INTENT

    def resolve(
        self,
        text: str,
        *,
        has_pending_confirmation: bool = False,
        last_content_id: str | None = None,
    ) -> DiscoverIntentModel:
        raw = text.strip()
        n = _norm(raw)

        if has_pending_confirmation:
            if n in {"oui", "ok", "yes", "confirme", "confirmer"}:
                return DiscoverIntentModel(
                    kind=DiscoverIntentKind.CONFIRM, confidence=0.99, raw=raw
                )
            if n in {"non", "annule", "annuler", "cancel"}:
                return DiscoverIntentModel(
                    kind=DiscoverIntentKind.CANCEL, confidence=0.99, raw=raw
                )

        # Multi-step: tendances + créateurs
        if (
            ("tendance" in n or "trend" in n)
            and ("createur" in n or "créateur" in n or "auteur" in n or "classement" in n)
            and ("trouve" in n or "montre" in n or "cherche" in n)
        ):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.MULTI_STEP,
                confidence=0.9,
                slots={
                    "pipeline": ["trend", "search", "ranking", "content"],
                    "query": raw,
                },
                raw=raw,
            )

        if (
            ("pourquoi" in n or "why" in n)
            and ("tendance" in n or "trend" in n)
            and ("similaire" in n or "autre" in n or "recommande" in n)
        ):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.MULTI_STEP,
                confidence=0.88,
                slots={
                    "pipeline": ["insight", "trend_analysis", "recommendation"],
                    "query": raw,
                },
                raw=raw,
            )

        if ("pourquoi" in n or "why" in n) and ("tendance" in n or "trend" in n):
            # Prefer trend analysis over generic content insight when both match
            if "similaire" in n or "autre" in n or "recommande" in n:
                pass  # handled by MULTI_STEP above
            else:
                return DiscoverIntentModel(
                    kind=DiscoverIntentKind.REQUEST_TREND_ANALYSIS,
                    confidence=0.9,
                    slots={"utterance": raw},
                    raw=raw,
                )

        if any(
            k in n
            for k in ("apercu ia", "insight", "analyse ce contenu")
        ) or (
            last_content_id
            and any(
                k in n
                for k in (
                    "pourquoi",
                    "qu est ce",
                    "qu'est-ce",
                    "que voit",
                    "qu est ce qu on voit",
                    "c est quoi",
                )
            )
            and ("contenu" in n or "publication" in n or "ici" in n or "voit" in n)
            and "tendance" not in n
            and "trend" not in n
        ):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
                confidence=0.9,
                slots={"content_id": last_content_id, "utterance": raw},
                raw=raw,
            )

        if any(
            k in n
            for k in (
                "ne me montre plus",
                "je ne veux plus",
                "moins de",
                "plus de contenus comme",
                "davantage",
                "ca m interesse",
                "ca m'interesse",
                "ce sujet m interesse",
            )
        ):
            negative = any(
                k in n for k in ("ne me montre plus", "je ne veux plus", "moins de")
            )
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.GIVE_FEEDBACK,
                confidence=0.88,
                slots={"negative": negative, "utterance": raw},
                raw=raw,
            )

        if any(
            k in n
            for k in (
                "preference",
                "parametre",
                "reglage",
                "settings",
            )
        ):
            if any(k in n for k in ("change", "modifie", "mets", "set")):
                return DiscoverIntentModel(
                    kind=DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE,
                    confidence=0.85,
                    slots={"utterance": raw},
                    raw=raw,
                )
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.OPEN_DISCOVER_SETTINGS,
                confidence=0.85,
                raw=raw,
            )

        if any(
            k in n
            for k in (
                "pourquoi tu me proposes",
                "pourquoi cette recommandation",
                "explique la recommandation",
                "explain recommendation",
            )
        ):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.EXPLAIN_RECOMMENDATION,
                confidence=0.9,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("recommande", "similaire", "comme celui", "plus comme")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.REQUEST_RECOMMENDATION,
                confidence=0.88,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("signale", "report", "signaler")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.REPORT_CONTENT,
                confidence=0.85,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("classe", "ranking", "top createur")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.OPEN_RANKINGS,
                confidence=0.9,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(
            k in n
            for k in ("filtre", "uniquement", "seulement", "categorie")
        ):
            cat = self._extract_category(n)
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.FILTER_CONTENT,
                confidence=0.88,
                slots={"category": cat, "utterance": raw},
                raw=raw,
            )

        if "suis " in n or "suivre" in n or "follow" in n:
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.FOLLOW_TOPIC,
                confidence=0.8,
                slots={"utterance": raw},
                raw=raw,
            )
        if "ne plus suivre" in n or "unfollow" in n:
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.UNFOLLOW_TOPIC,
                confidence=0.85,
                slots={"utterance": raw},
                raw=raw,
            )

        # Tendances before generic search ("montre moi les tendances…")
        if any(k in n for k in ("tendance", "trend")) and not any(
            k in n for k in ("cherche", "trouve", "search")
        ):
            if last_content_id and any(
                k in n
                for k in (
                    "est elle",
                    "est-elle",
                    "celle",
                    "celui",
                    "cette publication",
                    "ce contenu",
                )
            ):
                return DiscoverIntentModel(
                    kind=DiscoverIntentKind.REQUEST_TREND_ANALYSIS,
                    confidence=0.88,
                    slots={"utterance": raw, "content_id": last_content_id},
                    raw=raw,
                )
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.OPEN_TRENDS,
                confidence=0.85,
                slots={"query": raw},
                raw=raw,
            )

        if any(k in n for k in ("cherche", "trouve", "search", "montre moi les")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.SEARCH_DISCOVER,
                confidence=0.88,
                slots={"query": raw},
                raw=raw,
            )

        if any(k in n for k in ("decouvrir",)):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.OPEN_TRENDS,
                confidence=0.85,
                slots={"query": raw},
                raw=raw,
            )

        if any(k in n for k in ("resume", "recap")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.REQUEST_SUMMARY,
                confidence=0.85,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("retiens", "souviens", "remember")):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.REMEMBER,
                confidence=0.85,
                slots={"utterance": raw},
                raw=raw,
            )

        if last_content_id and any(
            k in n for k in ("celle ci", "celui ci", "ce contenu", "ici", "auteur")
        ):
            return DiscoverIntentModel(
                kind=DiscoverIntentKind.FOLLOW_UP,
                confidence=0.8,
                slots={"content_id": last_content_id, "utterance": raw},
                raw=raw,
            )

        return DiscoverIntentModel(
            kind=DiscoverIntentKind.UNKNOWN, confidence=0.2, raw=raw
        )

    def _extract_category(self, n: str) -> str | None:
        for cat in ("ia", "ai", "robotique", "sport", "musique", "tech", "video", "vidéo", "photo"):
            if cat in n:
                return cat
        return None


# ---------------------------------------------------------------------------
# Context
# ---------------------------------------------------------------------------


class DiscoverContextAgent:
    kind = DiscoverAgentKind.CONTEXT

    def __init__(self, context_engine: Any | None = None) -> None:
        self._context_engine = context_engine

    def build(
        self,
        base: DiscoverSessionSnapshot | None,
        *,
        user_id: str = "local",
        session_store: DiscoverSessionStore | None = None,
    ) -> DiscoverSessionSnapshot:
        snap = base or DiscoverSessionSnapshot()
        snap.user_id = snap.user_id or user_id
        snap.surface = snap.surface or "discover"
        if session_store:
            focus = session_store.get_focus(user_id)
            if not snap.content_id and focus.get("content_id"):
                snap.content_id = focus["content_id"]
            if not snap.trend_id and focus.get("trend_id"):
                snap.trend_id = focus["trend_id"]
            if not snap.category and focus.get("category"):
                snap.category = focus["category"]
            prefs = session_store.get_preferences(user_id)
            if prefs:
                snap.preferences = {**prefs, **snap.preferences}
                snap.blocked_categories = list(
                    prefs.get("blocked_categories") or snap.blocked_categories
                )
                snap.allowed_categories = list(
                    prefs.get("allowed_categories") or snap.allowed_categories
                )
        if self._context_engine is not None:
            try:
                uc = getattr(self._context_engine, "get_user_context", None)
                if callable(uc):
                    data = uc(user_id)
                    if isinstance(data, dict):
                        snap.metadata["user_context"] = {
                            k: data.get(k)
                            for k in ("topic", "task", "project")
                            if data.get(k) is not None
                        }
            except Exception:
                pass
        return snap


# ---------------------------------------------------------------------------
# Specialized agents
# ---------------------------------------------------------------------------


class TrendAgent:
    kind = DiscoverAgentKind.TREND

    def list_trends(
        self, snap: DiscoverSessionSnapshot, query: str | None = None
    ) -> DiscoverAgentResult:
        # Only metadata-grounded — no invented trends
        topics = list(snap.recent_topics or [])
        if snap.topic_title and snap.topic_title not in topics:
            topics.insert(0, snap.topic_title)
        if query:
            q = _norm(query)
            topics = [t for t in topics if q in _norm(t)] or topics
        if not topics:
            return DiscoverAgentResult(
                success=True,
                action="listTrends",
                message=(
                    "Aucun sujet tendance fourni dans le contexte actuel. "
                    "Données insuffisantes pour inventer une tendance."
                ),
                agent=self.kind.value,
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                measured_facts=[],
                uncertainty=["Aucun signal tendance fourni par FUNET."],
                events=["TrendOpened"],
                result={"trends": []},
            )
        facts = [f"Sujet disponible dans le contexte : {t}" for t in topics]
        return DiscoverAgentResult(
            success=True,
            action="listTrends",
            message=f"{len(topics)} sujet(s) tendance disponible(s) dans le contexte.",
            agent=self.kind.value,
            measured_facts=facts,
            events=["TrendOpened"],
            result={"trends": topics},
        )

    def plan_open(self, query: str | None = None) -> DiscoverPlanStepModel:
        return DiscoverPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="openTrends",
            agent=self.kind,
            label="Ouvrir Tendances",
            value=query,
            parameters={"query": query},
        )


class TrendAnalysisAgent:
    kind = DiscoverAgentKind.TREND_ANALYSIS

    def analyze(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        measured: list[str] = []
        interpretations: list[str] = []
        uncertainty: list[str] = []
        meta = snap.metadata or {}

        for key, label in (
            ("engagement_count", "Engagement mesuré"),
            ("like_count", "J’aime mesurés"),
            ("share_count", "Partages mesurés"),
            ("freshness", "Fraîcheur"),
            ("category", "Catégorie"),
        ):
            if meta.get(key) is not None:
                measured.append(f"{label} : {meta[key]}")

        if snap.topic_title:
            measured.append(f"Sujet associé : {snap.topic_title}")
        if snap.category:
            measured.append(f"Catégorie active : {snap.category}")

        if not measured:
            uncertainty.append(
                "Aucun signal d’engagement fourni — analyse factuelle impossible."
            )
            return DiscoverAgentResult(
                success=True,
                action="analyzeTrend",
                message=(
                    "Je ne dispose pas de métriques mesurées pour expliquer "
                    "pourquoi ce contenu est tendance."
                ),
                agent=self.kind.value,
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                uncertainty=uncertainty,
                result={"explanation": None},
            )

        interpretations.append(
            "Ces signaux fournis par FUNET peuvent contribuer à la visibilité "
            "Tendances — sans certitude sur le poids relatif de chaque métrique."
        )
        return DiscoverAgentResult(
            success=True,
            action="analyzeTrend",
            message="Analyse basée uniquement sur les signaux fournis.",
            agent=self.kind.value,
            measured_facts=measured,
            interpretations=interpretations,
            uncertainty=uncertainty,
            result={
                "measured_facts": measured,
                "interpretations": interpretations,
            },
        )


class RankingAgent:
    kind = DiscoverAgentKind.RANKING

    SUPPORTED = ("creators", "publications", "contents", "trends", "categories")

    def resolve(self, utterance: str, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        n = _norm(utterance)
        ranking = snap.active_ranking
        if "createur" in n or "créateur" in n or "auteur" in n:
            ranking = "creators"
        elif "publication" in n:
            ranking = "publications"
        elif "categorie" in n or "catégorie" in n:
            ranking = "categories"
        elif "contenu" in n:
            ranking = "contents"
        elif "tendance" in n or "trend" in n:
            ranking = "trends"

        if ranking is None:
            return DiscoverAgentResult(
                success=False,
                action="openRanking",
                message=(
                    "Quel classement veux-tu consulter ? "
                    "Créateurs, publications, contenus, tendances ou catégories."
                ),
                agent=self.kind.value,
                needs_clarification=True,
                status="AMBIGUOUS",
                result={"candidates": list(self.SUPPORTED)},
            )

        if ranking not in self.SUPPORTED:
            return DiscoverAgentResult(
                success=False,
                action="openRanking",
                message=f"Classement « {ranking} » non implémenté.",
                agent=self.kind.value,
                availability=DiscoverDataAvailability.NOT_AVAILABLE.value,
                code="ranking_not_implemented",
            )

        return DiscoverAgentResult(
            success=True,
            action="openRanking",
            message=f"Classement « {ranking} » prêt (données FUNET).",
            agent=self.kind.value,
            events=["RankingOpened"],
            result={"ranking": ranking},
        )

    def plan(self, ranking: str | None = None) -> DiscoverPlanStepModel:
        return DiscoverPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="openRanking",
            agent=self.kind,
            label="Ouvrir Classements",
            value=ranking,
            parameters={"ranking": ranking},
        )


class DiscoverSearchAgent:
    kind = DiscoverAgentKind.SEARCH

    def search(self, query: str, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        q = (query or "").strip()
        hits: list[dict[str, Any]] = []
        # Ground search on provided context only
        if snap.topic_title and _norm(q) in _norm(snap.topic_title) or (
            snap.topic_title and any(w in _norm(snap.topic_title) for w in _norm(q).split() if len(w) > 2)
        ):
            hits.append({"type": "topic", "id": snap.trend_id, "title": snap.topic_title})
        if snap.active_author and _norm(snap.active_author) in _norm(q):
            hits.append({"type": "author", "name": snap.active_author})
        if snap.caption and any(w in _norm(snap.caption) for w in _norm(q).split() if len(w) > 2):
            hits.append(
                {
                    "type": snap.content_type or "publication",
                    "id": snap.content_id,
                    "caption": snap.caption,
                }
            )
        if snap.category and _norm(snap.category) in _norm(q):
            hits.append({"type": "category", "name": snap.category})

        return DiscoverAgentResult(
            success=True,
            action="searchDiscover",
            message=f"{len(hits)} résultat(s) dans le contexte Discover fourni.",
            agent=self.kind.value,
            events=["DiscoverSearchCompleted"],
            availability=(
                DiscoverDataAvailability.AVAILABLE.value
                if hits
                else DiscoverDataAvailability.INSUFFICIENT_DATA.value
            ),
            uncertainty=(
                []
                if hits
                else ["Recherche limitée aux métadonnées fournies — pas d’index inventé."]
            ),
            result={"hits": hits, "query": q},
        )


class DiscoverContentAgent:
    kind = DiscoverAgentKind.CONTENT

    SUPPORTED_TYPES = ("photo", "video", "fuwrite", "short", "live", "publication", "annonce")

    def describe(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        ctype = (snap.content_type or "publication").lower()
        if ctype not in self.SUPPORTED_TYPES:
            return DiscoverAgentResult(
                success=True,
                action="describeContent",
                message=f"Type « {ctype} » hors formats connus — traité comme publication.",
                agent=self.kind.value,
                availability=DiscoverDataAvailability.UNKNOWN.value,
                result={"content_type": ctype},
            )
        return DiscoverAgentResult(
            success=True,
            action="describeContent",
            message=f"Contenu de type « {ctype} ».",
            agent=self.kind.value,
            measured_facts=[
                f"type={ctype}",
                f"id={snap.content_id or 'UNKNOWN'}",
                f"author={snap.active_author or 'UNKNOWN'}",
            ],
            events=["ContentOpened"],
            result={
                "content_id": snap.content_id,
                "content_type": ctype,
                "author": snap.active_author,
                "caption": snap.caption,
            },
        )


class ContentInsightAgent:
    """Adapter over ContentPreviewEngine — no second insight engine."""

    kind = DiscoverAgentKind.CONTENT_INSIGHT

    def __init__(self, content_preview_engine: Any | None = None) -> None:
        self._preview = content_preview_engine

    def insight(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        if self._preview is not None:
            try:
                from app.content_preview.content_preview_engine import (
                    ContentInsightRequest,
                )

                req = ContentInsightRequest(
                    publication_id=snap.content_id or "unknown",
                    content_type=snap.content_type or "publication",
                    caption=snap.caption or "",
                    author_name=snap.active_author or "",
                    topic_title=snap.topic_title,
                    language=snap.language or "FR",
                    user_id=snap.user_id or "local",
                )
                result = self._preview.analyze(req)
                data = result.to_dict() if hasattr(result, "to_dict") else dict(result)
                return DiscoverAgentResult(
                    success=True,
                    action="contentInsight",
                    message=data.get("summary") or "Aperçu IA prêt.",
                    agent=self.kind.value,
                    events=["ContentInsightRequested", "ContentInsightReady"],
                    result=data,
                    uncertainty=list(data.get("uncertainty") or []),
                )
            except Exception as exc:  # noqa: BLE001
                return DiscoverAgentResult(
                    success=False,
                    action="contentInsight",
                    message=f"Aperçu IA indisponible : {exc}",
                    agent=self.kind.value,
                    code="preview_error",
                )

        # Offline grounded fallback (same honesty rules)
        author = snap.active_author or "Auteur inconnu"
        if snap.caption:
            summary = (
                f"Cette publication montre un contenu de type "
                f"« {snap.content_type or 'publication'} » accompagné du message : "
                f"« {snap.caption} »."
            )
        else:
            summary = (
                "Le contenu semble être une publication, mais aucune légende "
                "n’est disponible dans le contexte."
            )
        return DiscoverAgentResult(
            success=True,
            action="contentInsight",
            message=summary,
            agent=self.kind.value,
            events=["ContentInsightReady"],
            measured_facts=[
                f"auteur={author}",
                f"type={snap.content_type or 'UNKNOWN'}",
            ],
            uncertainty=["Origine non déterminée"]
            if not (snap.metadata or {}).get("source")
            else [],
            result={
                "summary": summary,
                "author_context": author,
                "source_context": (snap.metadata or {}).get("source")
                or "Origine non déterminée",
                "conversation_context_id": str(uuid.uuid4()),
            },
        )


class DiscoverRecommendationAgent:
    kind = DiscoverAgentKind.RECOMMENDATION

    def __init__(self, recommendation_engine: Any | None = None) -> None:
        self._rec = recommendation_engine

    def recommend(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        blocked = set(_norm(c) for c in snap.blocked_categories)
        allowed = [_norm(c) for c in snap.allowed_categories if _norm(c) not in blocked]
        items: list[dict[str, Any]] = []
        if self._rec is not None:
            try:
                rows = self._rec.get_recommendations(snap.user_id) or []
                for r in rows:
                    cat = getattr(r, "category", None) or (
                        r.get("category") if isinstance(r, dict) else ""
                    )
                    if _norm(str(cat)) in blocked:
                        continue
                    items.append(
                        {
                            "title": getattr(r, "title", None)
                            or (r.get("title") if isinstance(r, dict) else str(r)),
                            "category": cat,
                        }
                    )
            except Exception:
                items = []
        if not items and snap.topic_title and _norm(snap.topic_title) not in blocked:
            items.append(
                {
                    "title": f"Similaire à « {snap.topic_title} »",
                    "category": snap.category or "general",
                    "grounded": True,
                    "reason_signals": [
                        s
                        for s in (
                            f"topic={snap.topic_title}",
                            f"category={snap.category}" if snap.category else None,
                            f"content_id={snap.content_id}" if snap.content_id else None,
                        )
                        if s
                    ],
                }
            )
        if allowed:
            items = [
                i
                for i in items
                if _norm(str(i.get("category") or "")) in allowed
                or not allowed
            ] or items
        return DiscoverAgentResult(
            success=True,
            action="recommend",
            message=f"{len(items)} recommandation(s) basée(s) sur préférences autorisées.",
            agent=self.kind.value,
            events=["RecommendationUpdated"],
            result={"items": items, "blocked": list(blocked)},
        )


class DiscoverCategoryAgent:
    kind = DiscoverAgentKind.CATEGORY

    def apply_filter(
        self, snap: DiscoverSessionSnapshot, category: str | None
    ) -> DiscoverAgentResult:
        cat = category or snap.category
        if not cat:
            return DiscoverAgentResult(
                success=False,
                action="filterCategory",
                message="Quelle catégorie veux-tu appliquer ?",
                agent=self.kind.value,
                needs_clarification=True,
            )
        return DiscoverAgentResult(
            success=True,
            action="filterCategory",
            message=f"Filtre catégorie « {cat} » appliqué (session).",
            agent=self.kind.value,
            events=["CategoryChanged"],
            result={"category": cat},
        )


class DiscoverPreferenceAgent:
    kind = DiscoverAgentKind.PREFERENCE

    def __init__(self, session_store: DiscoverSessionStore | None = None) -> None:
        self._session = session_store or DiscoverSessionStore()

    def open_settings(self) -> DiscoverAgentResult:
        return DiscoverAgentResult(
            success=True,
            action="openDiscoverSettings",
            message="Ouverture des paramètres Découvrir (source unique Tendances).",
            agent=self.kind.value,
            result={"settings_scope": "discover_unified"},
        )

    def update(
        self, user_id: str, updates: dict[str, Any]
    ) -> DiscoverAgentResult:
        prefs = self._session.update_preferences(user_id, updates)
        return DiscoverAgentResult(
            success=True,
            action="changeDiscoverPreference",
            message="Préférences Découvrir mises à jour (session).",
            agent=self.kind.value,
            events=["DiscoverPreferenceChanged"],
            result={"preferences": prefs},
        )

    def read(self, user_id: str) -> DiscoverAgentResult:
        prefs = self._session.get_preferences(user_id)
        return DiscoverAgentResult(
            success=True,
            action="readDiscoverPreference",
            message="Préférences Découvrir lues.",
            agent=self.kind.value,
            result={"preferences": prefs},
        )


class DiscoverFeedbackAgent:
    kind = DiscoverAgentKind.FEEDBACK

    def apply(
        self,
        snap: DiscoverSessionSnapshot,
        *,
        negative: bool,
        preference_agent: DiscoverPreferenceAgent,
    ) -> DiscoverAgentResult:
        updates: dict[str, Any] = {}
        cat = snap.category or snap.topic_title
        if negative and cat:
            blocked = list(snap.blocked_categories)
            if cat not in blocked:
                blocked.append(cat)
            updates["blocked_categories"] = blocked
            msg = f"Moins de contenus « {cat} » (préférence session)."
        elif cat:
            allowed = list(snap.allowed_categories)
            if cat not in allowed:
                allowed.append(cat)
            updates["allowed_categories"] = allowed
            msg = f"Plus de contenus « {cat} » (préférence session)."
        else:
            return DiscoverAgentResult(
                success=False,
                action="giveFeedback",
                message="Impossible d’appliquer le retour : catégorie/sujet inconnu.",
                agent=self.kind.value,
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
            )
        pref = preference_agent.update(snap.user_id, updates)
        return DiscoverAgentResult(
            success=True,
            action="giveFeedback",
            message=msg,
            agent=self.kind.value,
            events=["DiscoverPreferenceChanged"],
            result={"preference_update": pref.result},
        )


class DiscoverSafetyQualityAgent:
    kind = DiscoverAgentKind.SAFETY_QUALITY

    def check(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult | None:
        meta = snap.metadata or {}
        if meta.get("removed") or meta.get("unavailable"):
            return DiscoverAgentResult(
                success=False,
                action="safetyCheck",
                message="Ce contenu est indisponible ou a été retiré.",
                agent=self.kind.value,
                availability=DiscoverDataAvailability.NOT_AVAILABLE.value,
                permission_denied=False,
                code="content_unavailable",
            )
        if meta.get("reported"):
            return DiscoverAgentResult(
                success=True,
                action="safetyCheck",
                message="Contenu signalé — afficher avec prudence.",
                agent=self.kind.value,
                uncertainty=["Contenu signalé par la communauté."],
                result={"reported": True},
            )
        return None

    def deny_private(self) -> DiscoverAgentResult:
        return DiscoverAgentResult(
            success=False,
            action="privacyCheck",
            message="Accès refusé aux données privées hors surface Discover.",
            agent=self.kind.value,
            permission_denied=True,
            events=["PermissionDenied"],
            code="private_leak",
        )


class DiscoverMemorySummaryAgent:
    kind = DiscoverAgentKind.MEMORY_SUMMARY

    def __init__(
        self,
        memory_engine: Any | None = None,
        session_store: DiscoverSessionStore | None = None,
    ) -> None:
        self._memory = memory_engine
        self._session = session_store or DiscoverSessionStore()

    def summarize(self, snap: DiscoverSessionSnapshot) -> DiscoverAgentResult:
        topics = list(snap.recent_topics or [])
        if snap.topic_title:
            topics.insert(0, snap.topic_title)
        if topics:
            body = "Résumé (session) : sujets récents — " + ", ".join(topics[:5])
        else:
            body = (
                "Résumé (session) : aucun historique de découverte fourni. "
                "Aucune mémoire permanente écrite."
            )
        self._session.add_fact(
            snap.user_id, kind="summary", text=body, visibility="SESSION"
        )
        return DiscoverAgentResult(
            success=True,
            action="requestSummary",
            message=body,
            agent=self.kind.value,
            events=["SummaryReady"],
            result={"summary": body, "visibility": "SESSION", "persistent": False},
        )

    def remember(self, user_id: str, text: str) -> DiscoverAgentResult:
        if self._memory is None:
            return DiscoverAgentResult(
                success=False,
                action="remember",
                message="MemoryEngine indisponible.",
                agent=self.kind.value,
                code="memory_unavailable",
            )
        key = f"discover:{uuid.uuid4().hex[:8]}"
        try:
            self._memory.remember(user_id, key, text)
        except Exception as exc:  # noqa: BLE001
            return DiscoverAgentResult(
                success=False,
                action="remember",
                message=f"Échec mémoire : {exc}",
                agent=self.kind.value,
            )
        return DiscoverAgentResult(
            success=True,
            action="remember",
            message="Élément mémorisé explicitement (PERSISTENT).",
            agent=self.kind.value,
            result={"visibility": "PERSISTENT", "key": key},
        )
