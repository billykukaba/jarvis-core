"""Intent Understanding Engine — goal/intent classification on the Action path.

Not a parallel NLU brain: consumes Advanced Understanding output, produces
structured intents + ordered action plan for AdvancedActionEngine.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

from app.action_engine.understanding import normalize_light

logger = logging.getLogger("jarvis.intent")

CONF_HIGH = 0.82
CONF_MEDIUM = 0.58

# Domains (FUNET)
DOMAIN_NAVIGATION = "navigation"
DOMAIN_COMMUNICATION = "communication"
DOMAIN_PUBLICATION = "publication"
DOMAIN_FUSION = "fusion"
DOMAIN_SEARCH = "search"
DOMAIN_SYSTEM = "system"
DOMAIN_META = "meta"

_ACTION_DOMAIN: dict[str, str] = {
    "OPEN_HOME": DOMAIN_NAVIGATION,
    "OPEN_CHAT": DOMAIN_COMMUNICATION,
    "OPEN_FLOW": DOMAIN_NAVIGATION,
    "OPEN_DISCOVER": DOMAIN_NAVIGATION,
    "OPEN_FUSION": DOMAIN_FUSION,
    "OPEN_ME": DOMAIN_NAVIGATION,
    "CREATE_POST": DOMAIN_PUBLICATION,
    "SEARCH_USER": DOMAIN_SEARCH,
    "GO_BACK": DOMAIN_NAVIGATION,
    "CANCEL_ACTION": DOMAIN_META,
    "OPEN_NOTIFICATIONS": DOMAIN_SYSTEM,
    "OPEN_SETTINGS": DOMAIN_SYSTEM,
    "LOGOUT": DOMAIN_SYSTEM,
}

# Ordered classifiers: (compiled pattern, action_id, base_confidence, label)
_INTENT_RULES: tuple[tuple[re.Pattern[str], str, float, str], ...] = (
    # Communication
    (
        re.compile(
            r"(?:mes\s+)?(?:messages?|conversations?|discussions?|messagerie|inbox|dm|chat)\b|"
            r"(?:repondre|reponds|repond|ecrire|envoyer)\s+(?:a|un|une|au)?|"
            r"(?:je\s+veux\s+repondre|demarrer\s+une\s+discussion)"
        ),
        "OPEN_CHAT",
        0.9,
        "accéder au Chat",
    ),
    # Flow / videos
    (
        re.compile(
            r"\b(?:flow|reels?|clips?|shorts?|videos?(?:\s+courtes)?)\b|"
            r"(?:lance|lancer|regarder|voir)\s+(?:une\s+)?video|"
            r"(?:je\s+veux\s+regarder|mes\s+videos)"
        ),
        "OPEN_FLOW",
        0.88,
        "ouvrir Flow",
    ),
    # Home
    (
        re.compile(
            r"\b(?:home|accueil|page\s+principale|fil\s+d\s+actualite|feed)\b"
        ),
        "OPEN_HOME",
        0.9,
        "ouvrir Home",
    ),
    # Discover / nouveautés
    (
        re.compile(
            r"\b(?:decouvrir|discover|tendance|tendances|nouveautes?|explorer|explore)\b"
        ),
        "OPEN_DISCOVER",
        0.88,
        "ouvrir Découvrir",
    ),
    # Fusion
    (
        re.compile(
            r"\b(?:fusion|conference|reunion)\b|"
            r"(?:demarrer|lancer|rejoindre|inviter).{0,20}\bfusion\b|"
            r"(?:demarrer|lancer)\s+une\s+fusion"
        ),
        "OPEN_FUSION",
        0.9,
        "ouvrir Fusion",
    ),
    # Me / profile
    (
        re.compile(r"\b(?:moi|profil|mon\s+compte|page\s+moi)\b"),
        "OPEN_ME",
        0.88,
        "ouvrir Moi",
    ),
    # Publication
    (
        re.compile(
            r"(?:publie(?:r)?|poste(?:r)?|mets\s+en\s+ligne|"
            r"creer\s+(?:une\s+)?publication|je\s+veux\s+publier|"
            r"partager\s+(?:un\s+)?post)"
        ),
        "CREATE_POST",
        0.9,
        "créer une publication",
    ),
    # Search
    (
        re.compile(
            r"(?:cherche(?:r)?|trouve(?:r)?|recherche(?:r)?)\b|"
            r"ouvre\s+la\s+recherche"
        ),
        "SEARCH_USER",
        0.86,
        "rechercher",
    ),
    # Notifications / settings / logout / back / cancel
    (
        re.compile(r"\b(?:notifications?|alertes?)\b"),
        "OPEN_NOTIFICATIONS",
        0.9,
        "ouvrir les notifications",
    ),
    (
        re.compile(r"\b(?:parametres?|settings|reglages?)\b"),
        "OPEN_SETTINGS",
        0.9,
        "ouvrir les paramètres",
    ),
    (
        re.compile(r"\b(?:deconnecte(?:r)?|deconnexion|logout)\b"),
        "LOGOUT",
        0.92,
        "se déconnecter",
    ),
    (
        re.compile(r"\b(?:retour|retourne|reviens|page\s+precedente)\b"),
        "GO_BACK",
        0.88,
        "revenir en arrière",
    ),
    (
        re.compile(r"\b(?:annule(?:r)?|cancel|laisse\s+tomber)\b"),
        "CANCEL_ACTION",
        0.9,
        "annuler",
    ),
)

_SPLIT_RE = re.compile(
    r"\s+(?:et\s+puis|puis|ensuite|et\s+aussi|et)\s+",
    flags=re.IGNORECASE,
)

_PREF_ALIAS_RE = re.compile(
    r"(?:quand\s+je\s+dis|lorsque\s+je\s+dis)\s+(.+?)\s+"
    r"(?:ouvre\s+toujours|ca\s+veut\s+dire|je\s+veux\s+dire)\s+(.+)$",
    flags=re.IGNORECASE,
)

_SCREEN_BOOST: dict[str, dict[str, float]] = {
    "flow": {"OPEN_FLOW": 0.08, "OPEN_FUSION": 0.05},
    "chat": {"OPEN_CHAT": 0.08},
    "home": {"OPEN_HOME": 0.05, "OPEN_DISCOVER": 0.03},
    "fusion": {"OPEN_FUSION": 0.1},
    "me": {"OPEN_ME": 0.08},
}


def _level(confidence: float) -> str:
    if confidence >= CONF_HIGH:
        return "high"
    if confidence >= CONF_MEDIUM:
        return "medium"
    return "low"


class IntentUnderstandingEngine:
    """Central intent classifier + multi-intent planner (Action Engine package)."""

    def __init__(self, *, memory: Any | None = None) -> None:
        self._memory = memory

    def classify(
        self,
        *,
        user_id: str,
        text: str,
        corrected_text: str | None = None,
        context: dict[str, Any] | None = None,
        understanding_confidence: float | None = None,
    ) -> dict[str, Any]:
        """Return structured intents + ordered plan (never invents silently)."""
        started = time.perf_counter()
        ctx = dict(context or {})
        raw = (text or "").strip()
        corrected = normalize_light(corrected_text or raw)

        # Preference learning phrase
        learned = self._maybe_learn_pref(user_id, raw)
        if learned is not None:
            return {
                "success": True,
                "message": learned["message"],
                "intents": [],
                "primaryIntent": {},
                "plan": [],
                "confidence": 1.0,
                "confidenceLevel": "high",
                "needsClarification": False,
                "clarification": "",
                "multiIntent": False,
                "learned": True,
                "autoApplied": False,
                "ephemeral": False,
                "latencyMs": int((time.perf_counter() - started) * 1000),
                "payload": learned,
            }

        if not corrected:
            return self._clarify_result(
                "Je n'ai pas compris l'intention. Pouvez-vous préciser ?",
                started=started,
            )

        # User intent prefs (aliases → action)
        preferred = self._apply_intent_prefs(user_id, corrected)

        segments = self._split_segments(corrected)
        intents: list[dict[str, Any]] = []
        for idx, segment in enumerate(segments):
            hit = self._classify_segment(
                segment, context=ctx, preferred=preferred if idx == 0 else None
            )
            if hit:
                intents.append(hit)

        if not intents:
            return self._clarify_result(
                "Je ne suis pas sûr de votre intention. "
                "Voulez-vous ouvrir Chat, Flow ou Home ?",
                started=started,
                options=["OPEN_CHAT", "OPEN_FLOW", "OPEN_HOME"],
            )

        # Blend understanding confidence
        u_conf = (
            float(understanding_confidence)
            if understanding_confidence is not None
            else 1.0
        )
        for intent in intents:
            intent["confidence"] = round(
                min(float(intent["confidence"]), u_conf + 0.05), 3
            )
            intent["confidenceLevel"] = _level(intent["confidence"])

        primary = intents[0]
        overall = float(primary["confidence"])
        if len(intents) > 1:
            overall = min(overall, 0.85)  # multi-intent slightly cautious

        level = _level(overall)
        needs = level == "low"
        clarification = ""
        if needs:
            clarification = (
                f"Je pense que vous voulez {primary.get('label')}. Est-ce correct ?"
            )
        elif level == "medium":
            clarification = (
                f"Je pense que vous voulez {primary.get('label')}. Je confirme ?"
            )

        plan = [
            {
                "order": i + 1,
                "actionId": it["actionId"],
                "domain": it["domain"],
                "segment": it["segment"],
                "label": it["label"],
            }
            for i, it in enumerate(intents)
        ]

        message = (
            f"Intention : {primary['label']}."
            if len(intents) == 1
            else f"{len(intents)} intentions détectées — je commence par {primary['label']}."
        )

        return {
            "success": True,
            "message": message,
            "intents": intents,
            "primaryIntent": primary,
            "plan": plan,
            "confidence": round(overall, 3),
            "confidenceLevel": level,
            "needsClarification": needs,
            "clarification": clarification,
            "multiIntent": len(intents) > 1,
            "matchText": primary.get("segment") or corrected,
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "intentEngine": True,
                "domains": list({it["domain"] for it in intents}),
                "segmentCount": len(segments),
            },
        }

    def learn_preference(
        self,
        *,
        user_id: str,
        alias: str,
        target: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        if not consent_store:
            return {
                "success": False,
                "message": "Enregistrement refusé — consentStore requis.",
                "autoApplied": False,
                "payload": {"warnings": ["consentStore manquant"]},
            }
        action = self._target_to_action(target)
        if not action:
            return {
                "success": False,
                "message": "Cible d'intention inconnue.",
                "autoApplied": False,
            }
        key = normalize_light(alias)
        if self._memory is not None and key:
            try:
                self._memory.set_preference(user_id, f"intent.alias.{key}", action)
            except Exception:
                logger.exception("intent learn_preference failed")
        return {
            "success": True,
            "message": f"D'accord — « {alias} » ouvrira {target}.",
            "primaryIntent": {"actionId": action, "label": target},
            "autoApplied": False,
            "ephemeral": False,
            "payload": {"alias": key, "target": action},
        }

    def plan_actions(self, classification: dict[str, Any]) -> list[dict[str, Any]]:
        """Ordered action plan for host / Action Engine."""
        return list(classification.get("plan") or [])

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _split_segments(self, text: str) -> list[str]:
        parts = [p.strip() for p in _SPLIT_RE.split(text) if p and p.strip()]
        return parts if parts else [text]

    def _classify_segment(
        self,
        segment: str,
        *,
        context: dict[str, Any],
        preferred: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if preferred and preferred.get("actionId"):
            action = str(preferred["actionId"])
            return {
                "actionId": action,
                "domain": _ACTION_DOMAIN.get(action, DOMAIN_NAVIGATION),
                "label": preferred.get("label") or action,
                "segment": segment,
                "confidence": float(preferred.get("confidence") or 0.95),
                "confidenceLevel": "high",
                "source": "user_pref",
            }

        # "répond à Jean" → search / open chat toward user
        reply_m = re.search(
            r"(?:repondre|reponds|repond|ecrire)\s+(?:a|au|a\s+la)?\s*(.+)$", segment
        )
        if reply_m:
            who = reply_m.group(1).strip()
            if who and who not in {"quelqu un", "quelquun", "un ami", "quelqu"}:
                return {
                    "actionId": "SEARCH_USER",
                    "domain": DOMAIN_SEARCH,
                    "label": f"trouver {who} pour répondre",
                    "segment": f"cherche {who}",
                    "confidence": 0.84,
                    "confidenceLevel": "high",
                    "source": "reply_to_user",
                    "params": {"query": who},
                }
            return {
                "actionId": "OPEN_CHAT",
                "domain": DOMAIN_COMMUNICATION,
                "label": "accéder au Chat pour répondre",
                "segment": "ouvre chat",
                "confidence": 0.86,
                "confidenceLevel": "high",
                "source": "reply_generic",
            }

        # Context-specific: Flow + live
        screen = normalize_light(
            str(context.get("current_screen") or context.get("screen") or "")
        )
        if screen == "flow" and re.search(r"\blive\b", segment):
            return {
                "actionId": "OPEN_FUSION",
                "domain": DOMAIN_FUSION,
                "label": "ouvrir un live / Fusion",
                "segment": segment,
                "confidence": 0.72,
                "confidenceLevel": "medium",
                "source": "context_flow_live",
            }

        best: dict[str, Any] | None = None
        best_score = 0.0
        for pattern, action_id, base_conf, label in _INTENT_RULES:
            if not pattern.search(segment):
                continue
            score = base_conf
            boosts = _SCREEN_BOOST.get(screen) or {}
            score = min(0.99, score + float(boosts.get(action_id, 0.0)))
            if segment in {
                "chat",
                "messages",
                "flow",
                "home",
                "accueil",
                "fusion",
                "moi",
                "profil",
            }:
                score = min(0.99, score + 0.05)
            if score > best_score:
                best_score = score
                best = {
                    "actionId": action_id,
                    "domain": _ACTION_DOMAIN.get(action_id, DOMAIN_NAVIGATION),
                    "label": label,
                    "segment": segment,
                    "confidence": round(score, 3),
                    "confidenceLevel": _level(score),
                    "source": "rule",
                }
        return best

    def _apply_intent_prefs(
        self, user_id: str, corrected: str
    ) -> dict[str, Any] | None:
        if self._memory is None:
            return None
        try:
            prefs = dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            return None
        aliases = [
            (k[len("intent.alias.") :], v)
            for k, v in prefs.items()
            if isinstance(k, str) and k.startswith("intent.alias.")
        ]
        aliases.sort(key=lambda x: -len(x[0]))
        for alias, target in aliases:
            if not alias:
                continue
            if corrected == alias or f" {alias} " in f" {corrected} ":
                action = str(target)
                if not action.startswith("OPEN_") and action.upper().startswith(
                    "OPEN_"
                ):
                    action = action.upper()
                if action in _ACTION_DOMAIN or action.startswith("OPEN_"):
                    return {
                        "actionId": action,
                        "label": f"préférence « {alias} » → {action}",
                        "confidence": 0.96,
                    }
        return None

    def _maybe_learn_pref(self, user_id: str, raw: str) -> dict[str, Any] | None:
        n = normalize_light(raw)
        m = _PREF_ALIAS_RE.search(n)
        if not m:
            return None
        alias, target = m.group(1).strip(), m.group(2).strip()
        action = self._target_to_action(target)
        if not action:
            return {
                "message": "Je n'ai pas pu associer cette préférence à une action FUNET.",
                "ok": False,
            }
        if self._memory is not None:
            try:
                self._memory.set_preference(
                    user_id, f"intent.alias.{normalize_light(alias)}", action
                )
            except Exception:
                logger.exception("intent pref learn failed")
        return {
            "message": (
                f"D'accord — quand vous direz « {alias} », "
                f"j'ouvrirai toujours {target}."
            ),
            "alias": normalize_light(alias),
            "target": action,
            "ok": True,
        }

    def _target_to_action(self, target: str) -> str | None:
        t = normalize_light(target)
        mapping = {
            "flow": "OPEN_FLOW",
            "video": "OPEN_FLOW",
            "videos": "OPEN_FLOW",
            "chat": "OPEN_CHAT",
            "messages": "OPEN_CHAT",
            "home": "OPEN_HOME",
            "accueil": "OPEN_HOME",
            "fusion": "OPEN_FUSION",
            "moi": "OPEN_ME",
            "profil": "OPEN_ME",
            "decouvrir": "OPEN_DISCOVER",
            "tendance": "OPEN_DISCOVER",
        }
        for key, action in mapping.items():
            if key in t.split() or t == key:
                return action
        if t.startswith("open_"):
            return t.upper()
        return None

    def _clarify_result(
        self,
        message: str,
        *,
        started: float,
        options: list[str] | None = None,
    ) -> dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "intents": [],
            "primaryIntent": {},
            "plan": [],
            "confidence": 0.3,
            "confidenceLevel": "low",
            "needsClarification": True,
            "clarification": message,
            "multiIntent": False,
            "matchText": "",
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "intentEngine": True,
                "neverSilent": True,
                "options": options or [],
            },
        }
