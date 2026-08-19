"""Decision Assistant Core — advise, never decide for the user.

Extends existing DecisionEngine package (no parallel brain).
Composes Memory / Goals / Creator context when available.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Any

logger = logging.getLogger("jarvis.decision_assistant")

_MAX_HISTORY = 30

_PUBLISH_RE = re.compile(
    r"\b(?:publier|publication|post(?:er)?|video|vid[eé]o|contenu)\b",
    flags=re.IGNORECASE,
)
_FUSION_RE = re.compile(
    r"\b(?:fusion|r[eé]union|meeting|appel|live\s+partag)\b",
    flags=re.IGNORECASE,
)
_SOCIAL_RE = re.compile(
    r"\b(?:suivre|follow|like|aimer|commenter|interagir|social|ami)\b",
    flags=re.IGNORECASE,
)
_CHOICE_RE = re.compile(
    r"(?:quel\s+choix|que\s+(?:me\s+)?conseille|que\s+faire|"
    r"pr[eé]f[eé]rable|recommande|avis|conseil|"
    r"which|recommend|should\s+i)",
    flags=re.IGNORECASE,
)
_SIMPLE_PREF_KEYS = (
    "decision.style",
    "ui.simplicity",
    "personality.simplicity",
    "prefs.simplicity",
)


def _norm(text: str) -> str:
    import unicodedata

    text = unicodedata.normalize("NFD", (text or "").strip().lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _conf_label(score: float) -> str:
    if score >= 0.78:
        return "high"
    if score >= 0.55:
        return "medium"
    return "low"


class DecisionAssistantCore:
    """Lightweight decision assistance — options + explain + human control."""

    def __init__(
        self,
        *,
        memory: Any | None = None,
        goals: Any | None = None,
        creator: Any | None = None,
        legacy_engine: Any | None = None,
    ) -> None:
        self._memory = memory
        self._goals = goals
        self._creator = creator
        self._legacy = legacy_engine
        self._history: dict[str, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=_MAX_HISTORY)
        )

    def bind(
        self,
        *,
        memory: Any | None = None,
        goals: Any | None = None,
        creator: Any | None = None,
    ) -> None:
        if memory is not None:
            self._memory = memory
        if goals is not None:
            self._goals = goals
        if creator is not None:
            self._creator = creator

    # ------------------------------------------------------------------
    # Public intelligence
    # ------------------------------------------------------------------

    def analyze(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        ctx = dict(context or {})
        prefs = self._prefs(user_id)
        goals = self._goal_titles(user_id)
        domain = self._detect_domain(text, ctx)
        simplicity = self._prefers_simplicity(prefs)

        signals = {
            "domain": domain,
            "goals": goals[:5],
            "simplicityPreferred": simplicity,
            "screen": ctx.get("current_screen") or ctx.get("screen"),
            "preferenceKeysUsed": [
                k for k in prefs if k.startswith("decision.") or k in _SIMPLE_PREF_KEYS
            ][:8],
        }
        message = (
            f"Situation analysée ({domain}). "
            "Je peux proposer des options — vous décidez."
        )
        return {
            "success": True,
            "message": message,
            "domain": domain,
            "signals": signals,
            "goals": goals[:5],
            "autoApplied": False,
            "needsUserChoice": True,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "advisoryOnly": True,
                "humanControl": True,
                "signals": signals,
            },
        }

    def options(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        analysis = self.analyze(user_id=user_id, text=text, context=context)
        domain = analysis["domain"]
        prefs = self._prefs(user_id)
        simplicity = self._prefers_simplicity(prefs)
        goals = analysis.get("goals") or []
        opts = self._generate_options(
            user_id=user_id,
            domain=domain,
            text=text,
            simplicity=simplicity,
            goals=goals,
        )
        return {
            "success": True,
            "message": (
                "Voici plusieurs possibilités. Choisissez celle qui vous convient."
            ),
            "domain": domain,
            "options": opts,
            "goals": goals[:5],
            "autoApplied": False,
            "needsUserChoice": True,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "advisoryOnly": True,
                "humanControl": True,
                "count": len(opts),
            },
        }

    def consequences(
        self,
        *,
        user_id: str,
        text: str,
        option_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        opts_data = self.options(user_id=user_id, text=text, context=context)
        opts = list(opts_data.get("options") or [])
        chosen = None
        if option_id:
            chosen = next((o for o in opts if o.get("id") == option_id), None)
        if chosen is None and opts:
            chosen = opts[0]

        if not chosen:
            return {
                "success": True,
                "message": "Pas assez de contexte pour évaluer les conséquences.",
                "pros": [],
                "cons": [],
                "risks": ["Manque d'informations."],
                "autoApplied": False,
                "needsUserChoice": True,
                "latencyMs": int((time.perf_counter() - started) * 1000),
                "payload": {"advisoryOnly": True},
            }

        return {
            "success": True,
            "message": (
                f"Conséquences pour « {chosen.get('title')} » — "
                "à vous de trancher."
            ),
            "option": chosen,
            "pros": list(chosen.get("pros") or []),
            "cons": list(chosen.get("cons") or []),
            "risks": list(chosen.get("risks") or []),
            "autoApplied": False,
            "needsUserChoice": True,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"advisoryOnly": True, "humanControl": True},
        }

    def recommend(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        opts_data = self.options(user_id=user_id, text=text, context=context)
        opts = list(opts_data.get("options") or [])
        prefs = self._prefs(user_id)
        simplicity = self._prefers_simplicity(prefs)
        goals = opts_data.get("goals") if "goals" in opts_data else self._goal_titles(user_id)

        # Prefer highest score; boost simplicity match
        for o in opts:
            score = float(o.get("score") or 0.5)
            if simplicity and o.get("simple"):
                score = min(0.95, score + 0.12)
            if goals and any(
                g.lower() in (o.get("alignsWith") or "").lower() for g in goals
            ):
                score = min(0.95, score + 0.08)
            o["score"] = round(score, 3)
            o["confidence"] = _conf_label(score)

        opts.sort(key=lambda x: float(x.get("score") or 0), reverse=True)
        top = opts[0] if opts else None
        conf = float(top.get("score") or 0.5) if top else 0.4
        label = _conf_label(conf)

        if top and label == "high":
            msg = (
                f"Je recommande « {top['title']} » — "
                "cela correspond fortement à vos préférences. "
                "La décision reste la vôtre."
            )
        elif top:
            msg = (
                f"Suggestion possible : « {top['title']} ». "
                "Comparez les options avant de choisir."
            )
        else:
            msg = "Je manque de contexte pour recommander. Précisez votre objectif."

        used = []
        if prefs:
            used.append("préférences mémoire")
        if goals:
            used.append("objectifs")
        if context:
            used.append("contexte FUNET")
        used.append("heuristiques locales")

        return {
            "success": True,
            "message": msg,
            "recommendation": top,
            "options": opts,
            "confidence": round(conf, 3),
            "confidenceLevel": label,
            "explanation": {
                "why": (top or {}).get("why") or "Analyse heuristique du contexte.",
                "used": used,
                "limits": [
                    "Pas d'exécution automatique.",
                    "Conseil uniquement — vous validez.",
                    "Pas de LLM payant requis.",
                ],
            },
            "autoApplied": False,
            "needsUserChoice": True,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "advisoryOnly": True,
                "humanControl": True,
                "neverAutoExecute": True,
            },
        }

    def explain(
        self,
        *,
        user_id: str,
        text: str = "",
        option_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        rec = self.recommend(user_id=user_id, text=text or "conseil", context=context)
        option = rec.get("recommendation")
        if option_id:
            option = next(
                (o for o in (rec.get("options") or []) if o.get("id") == option_id),
                option,
            )
        explanation = dict(rec.get("explanation") or {})
        if option:
            explanation["why"] = option.get("why") or explanation.get("why")
            explanation["optionId"] = option.get("id")
            explanation["title"] = option.get("title")

        return {
            "success": True,
            "message": (
                f"Pourquoi : {explanation.get('why', 'Contexte insuffisant.')} "
                "Informations utilisées : "
                + ", ".join(explanation.get("used") or ["heuristiques"])
                + ". Limites : conseil non exécuté automatiquement."
            ),
            "explanation": explanation,
            "option": option,
            "autoApplied": False,
            "needsUserChoice": True,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"advisoryOnly": True},
        }

    def choose(
        self,
        *,
        user_id: str,
        option_id: str,
        text: str = "",
        consent_store: bool = False,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record user choice — never auto-executes an action."""
        started = time.perf_counter()
        opts_data = self.options(
            user_id=user_id, text=text or "choix", context=context
        )
        chosen = next(
            (o for o in (opts_data.get("options") or []) if o.get("id") == option_id),
            None,
        )
        entry = {
            "id": f"dec_{uuid.uuid4().hex[:10]}",
            "optionId": option_id,
            "title": (chosen or {}).get("title") or option_id,
            "domain": opts_data.get("domain"),
            "ts": time.time(),
            "stored": False,
        }
        self._history[user_id].append(entry)

        if consent_store and self._memory is not None:
            try:
                self._memory.set_preference(
                    user_id,
                    f"decision.last_choice.{opts_data.get('domain')}",
                    option_id,
                )
                entry["stored"] = True
            except Exception:
                logger.exception("decision history store failed")

        action_hint = (chosen or {}).get("actionHint")
        return {
            "success": True,
            "message": (
                f"Choix enregistré : « {entry['title']} ». "
                "Je n'exécute rien sans votre validation explicite."
            ),
            "choice": entry,
            "suggestedAction": action_hint,
            "requiresConfirmation": bool(action_hint),
            "autoApplied": False,
            "needsUserChoice": False,
            "ephemeral": not entry["stored"],
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "humanControl": True,
                "neverAutoExecute": True,
                "actionHint": action_hint,
            },
        }

    def history(
        self,
        *,
        user_id: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        items = list(self._history.get(user_id, []))
        prefs_hint = {}
        if consent_store and self._memory is not None:
            try:
                prefs = self._prefs(user_id)
                prefs_hint = {
                    k: v
                    for k, v in prefs.items()
                    if str(k).startswith("decision.")
                }
            except Exception:
                prefs_hint = {}
        return {
            "success": True,
            "message": (
                f"{len(items)} décision(s) en session."
                if items
                else "Aucune décision enregistrée dans cette session."
            ),
            "history": items,
            "preferences": prefs_hint if consent_store else {},
            "autoApplied": False,
            "ephemeral": True,
            "payload": {"consentRequiredForPersist": True},
        }

    def feedback(
        self,
        *,
        user_id: str,
        text: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        """User corrects a bad recommendation — adapt prefs with consent."""
        started = time.perf_counter()
        n = _norm(text)
        adapted = False
        note = "Retour noté pour cette session."

        if "simple" in n or "simplicite" in n or "plus simple" in n:
            if consent_store and self._memory is not None:
                try:
                    self._memory.set_preference(user_id, "decision.style", "simple")
                    adapted = True
                    note = "J'adapterai vers des options plus simples (consentement)."
                except Exception:
                    logger.exception("decision feedback pref failed")
            else:
                note = "Pour mémoriser « simplicité », activez consentStore."

        if "detail" in n or "complet" in n or "approfond" in n:
            if consent_store and self._memory is not None:
                try:
                    self._memory.set_preference(user_id, "decision.style", "detailed")
                    adapted = True
                    note = "J'adapterai vers des options plus détaillées."
                except Exception:
                    logger.exception("decision feedback pref failed")

        self._history[user_id].append(
            {
                "id": f"fb_{uuid.uuid4().hex[:8]}",
                "kind": "feedback",
                "text": text[:160],
                "adapted": adapted,
                "ts": time.time(),
            }
        )
        return {
            "success": True,
            "message": note,
            "adapted": adapted,
            "autoApplied": False,
            "needsUserChoice": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"humanControl": True},
        }

    def assist(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        """Smart router: feedback / recommend / options."""
        n = _norm(text)
        if any(w in n for w in ("mauvais conseil", "pas ca", "incorrect", "tu te trompes")):
            return self.feedback(
                user_id=user_id, text=text, consent_store=consent_store
            )
        if _CHOICE_RE.search(text) or len(n.split()) <= 12:
            return self.recommend(user_id=user_id, text=text, context=context)
        return self.options(user_id=user_id, text=text, context=context)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            return dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            return {}

    def _prefers_simplicity(self, prefs: dict[str, Any]) -> bool:
        style = str(prefs.get("decision.style") or "").lower()
        if style in {"simple", "minimal", "fast"}:
            return True
        for k in _SIMPLE_PREF_KEYS:
            v = prefs.get(k)
            if v in (True, "true", "simple", "high", 1):
                return True
        return False

    def _goal_titles(self, user_id: str) -> list[str]:
        titles: list[str] = []
        if self._goals is not None:
            try:
                # GoalCollaborationSuite.store.list_for
                store = getattr(self._goals, "store", None)
                if store is not None:
                    for g in store.list_for(user_id) or []:
                        t = getattr(g, "title", None) or (
                            g.get("title") if isinstance(g, dict) else None
                        )
                        if t:
                            titles.append(str(t))
            except Exception:
                logger.exception("decision goals lookup failed")
        if self._memory is not None:
            try:
                prefs = self._prefs(user_id)
                recent = prefs.get("goals.recent_titles")
                if isinstance(recent, list):
                    titles.extend(str(x) for x in recent if x)
            except Exception:
                pass
        # dedupe
        seen: set[str] = set()
        out: list[str] = []
        for t in titles:
            k = t.lower()
            if k not in seen:
                seen.add(k)
                out.append(t)
        return out

    def _detect_domain(self, text: str, context: dict[str, Any]) -> str:
        screen = str(context.get("current_screen") or context.get("screen") or "").lower()
        if _PUBLISH_RE.search(text) or screen in {"publish", "create", "composer"}:
            return "publish"
        if _FUSION_RE.search(text) or screen in {"fusion", "live"}:
            return "fusion"
        if _SOCIAL_RE.search(text) or screen in {"social", "discover", "tendance"}:
            return "social"
        if any(w in _norm(text) for w in ("audience", "croissance", "visibilite")):
            return "growth"
        if _CHOICE_RE.search(text):
            return "general"
        return "general"

    def _generate_options(
        self,
        *,
        user_id: str,
        domain: str,
        text: str,
        simplicity: bool,
        goals: list[str],
    ) -> list[dict[str, Any]]:
        audience = any(
            "audience" in g.lower() or "croissance" in g.lower() or "visibil" in g.lower()
            for g in goals
        ) or "audience" in _norm(text)

        if domain == "publish":
            opts = [
                {
                    "id": "pub_now",
                    "title": "Publier maintenant",
                    "simple": True,
                    "score": 0.72 if simplicity else 0.62,
                    "pros": ["Rapide", "Contenu en ligne tout de suite"],
                    "cons": ["Moins d'optimisation"],
                    "risks": ["Portée potentiellement plus faible"],
                    "why": "Action directe si le contenu est prêt.",
                    "alignsWith": "publication",
                    "actionHint": "CREATE_POST",
                },
                {
                    "id": "pub_improve",
                    "title": "Améliorer la description avant de publier",
                    "simple": False,
                    "score": 0.7 if not simplicity else 0.58,
                    "pros": ["Meilleure clarté", "Plus d'engagement possible"],
                    "cons": ["Prend quelques minutes"],
                    "risks": ["Retard de publication"],
                    "why": "Une description claire aide la découverte.",
                    "alignsWith": "qualité",
                    "actionHint": None,
                },
                {
                    "id": "pub_timing",
                    "title": "Choisir un meilleur moment",
                    "simple": False,
                    "score": 0.78 if audience else 0.65,
                    "pros": ["Meilleure audience potentielle", "Aligné croissance"],
                    "cons": ["Publication différée"],
                    "risks": ["Oublier de publier plus tard"],
                    "why": "Les horaires influencent la portée.",
                    "alignsWith": "audience",
                    "actionHint": None,
                },
            ]
            if self._creator is not None:
                opts[1]["why"] += " (Creator Intelligence disponible pour aider)."
            return opts

        if domain == "fusion":
            return [
                {
                    "id": "fus_now",
                    "title": "Ouvrir Fusion maintenant",
                    "simple": True,
                    "score": 0.75 if simplicity else 0.68,
                    "pros": ["Démarrage immédiat"],
                    "cons": ["Peu de préparation"],
                    "risks": ["Session moins structurée"],
                    "why": "Idéal pour une discussion rapide.",
                    "alignsWith": "collaboration",
                    "actionHint": "OPEN_FUSION",
                },
                {
                    "id": "fus_prepare",
                    "title": "Préparer l'ordre du jour puis lancer",
                    "simple": False,
                    "score": 0.7,
                    "pros": ["Clarté pour les participants"],
                    "cons": ["Un peu plus long"],
                    "risks": ["Retard du live"],
                    "why": "Utile pour les réunions importantes.",
                    "alignsWith": "qualité",
                    "actionHint": "OPEN_FUSION",
                },
                {
                    "id": "fus_later",
                    "title": "Planifier pour plus tard",
                    "simple": True,
                    "score": 0.6,
                    "pros": ["Flexibilité horaire"],
                    "cons": ["Pas d'échange immédiat"],
                    "risks": ["Oubli"],
                    "why": "Si les participants ne sont pas disponibles.",
                    "alignsWith": "planning",
                    "actionHint": None,
                },
            ]

        if domain == "social":
            return [
                {
                    "id": "soc_engage",
                    "title": "Interagir maintenant (like / commentaire)",
                    "simple": True,
                    "score": 0.74 if simplicity else 0.66,
                    "pros": ["Rapport social immédiat"],
                    "cons": ["Peu de stratégie"],
                    "risks": ["Bruit si trop fréquent"],
                    "why": "Renforce les liens rapidement.",
                    "alignsWith": "communauté",
                    "actionHint": None,
                },
                {
                    "id": "soc_follow",
                    "title": "Suivre des créateurs alignés",
                    "simple": True,
                    "score": 0.7 if audience else 0.64,
                    "pros": ["Feed plus pertinent"],
                    "cons": ["Demande du tri"],
                    "risks": ["Surcharge d'infos"],
                    "why": "Améliore la découverte à long terme.",
                    "alignsWith": "audience",
                    "actionHint": "OPEN_DISCOVER",
                },
                {
                    "id": "soc_wait",
                    "title": "Observer avant d'interagir",
                    "simple": False,
                    "score": 0.55,
                    "pros": ["Moins d'erreurs de ton"],
                    "cons": ["Moins de visibilité"],
                    "risks": ["Opportunité manquée"],
                    "why": "Utile si le contexte est ambigu.",
                    "alignsWith": "prudence",
                    "actionHint": None,
                },
            ]

        if domain == "growth" or audience:
            return [
                {
                    "id": "gr_content",
                    "title": "Publier du contenu régulier",
                    "simple": True,
                    "score": 0.8,
                    "pros": ["Croissance organique"],
                    "cons": ["Effort continu"],
                    "risks": ["Fatigue créative"],
                    "why": "Aligné avec un objectif d'audience.",
                    "alignsWith": "audience",
                    "actionHint": "CREATE_POST",
                },
                {
                    "id": "gr_timing",
                    "title": "Optimiser les horaires de publication",
                    "simple": False,
                    "score": 0.72,
                    "pros": ["Meilleure portée"],
                    "cons": ["Nécessite observation"],
                    "risks": ["Sur-optimisation"],
                    "why": "Complète une stratégie de contenu.",
                    "alignsWith": "audience",
                    "actionHint": None,
                },
                {
                    "id": "gr_engage",
                    "title": "Augmenter les interactions sociales",
                    "simple": True,
                    "score": 0.68,
                    "pros": ["Communauté plus active"],
                    "cons": ["Temps passé"],
                    "risks": ["Dispersion"],
                    "why": "L'audience croît aussi par l'échange.",
                    "alignsWith": "communauté",
                    "actionHint": "OPEN_DISCOVER",
                },
            ]

        # general
        base = [
            {
                "id": "gen_simple",
                "title": "Choisir l'option la plus simple",
                "simple": True,
                "score": 0.8 if simplicity else 0.6,
                "pros": ["Moins de friction", "Décision rapide"],
                "cons": ["Moins d'optimisation"],
                "risks": ["Sous-estimer un enjeu"],
                "why": "La simplicité réduit la charge mentale.",
                "alignsWith": "simplicité",
                "actionHint": None,
            },
            {
                "id": "gen_balanced",
                "title": "Évaluer avantages / risques puis décider",
                "simple": False,
                "score": 0.72,
                "pros": ["Décision éclairée"],
                "cons": ["Un peu plus long"],
                "risks": ["Paralysie d'analyse"],
                "why": "Utile quand plusieurs critères comptent.",
                "alignsWith": "qualité",
                "actionHint": None,
            },
            {
                "id": "gen_ask",
                "title": "Préciser l'objectif avant de choisir",
                "simple": True,
                "score": 0.65,
                "pros": ["Meilleure pertinence ensuite"],
                "cons": ["Pas de décision immédiate"],
                "risks": ["Retard"],
                "why": "Le contexte manque encore.",
                "alignsWith": "clarté",
                "actionHint": None,
            },
        ]
        # Enrich with legacy engine hint when available (same DecisionEngine brain)
        if self._legacy is not None and text.strip():
            try:
                legacy = self._legacy.make_decision(user_id, text)
                base[1]["why"] = (
                    f"{base[1]['why']} (piste : {legacy.decision})"
                )
            except Exception:
                logger.exception("legacy make_decision enrich failed")
        return base
