"""Advanced Action Engine — Intention → Validation → Resolve → Params → Host envelope.

FUNET never decides; it only executes the returned action envelope.
"""

from __future__ import annotations

import logging
import re
import time
import unicodedata
from typing import Any

from app.action_engine.catalog import ActionCatalog
from app.action_engine.hitl import permission_allowed, requires_confirmation
from app.action_engine.intent import IntentUnderstandingEngine
from app.action_engine.schemas import ActionErrorCode, ActionSpec
from app.action_engine.understanding import AdvancedUnderstandingEngine

logger = logging.getLogger("jarvis.action_engine")

_FILLER_RE = re.compile(
    r"\b(?:hum+|euh+|heu+|bah|ben|alors|donc|voila|voilà|ok|"
    r"s\s+il\s+(?:te|vous)\s+plait|stp|svp)\b",
    flags=re.IGNORECASE,
)

_PUBLISH_PLACEHOLDERS = frozenset(
    {
        "un message",
        "une publication",
        "quelque chose",
        "qqch",
        "un truc",
        "un post",
        "du contenu",
        "ceci",
        "cela",
        "ca",
        "ça",
    }
)

_SEARCH_PLACEHOLDERS = frozenset(
    {
        "un utilisateur",
        "une personne",
        "quelqu un",
        "quelquun",
        "cet utilisateur",
        "cette personne",
        "un profil",
        "le profil",
        "utilisateur",
        "personne",
        "membre",
        "profil",
    }
)

_INCOMPLETE_OPEN_RE = re.compile(
    r"^(?:ouvre|ouvrir|ouvre[rz]?|va|vas|aller|montre|montrer|affiche|afficher|"
    r"lance|lancer)$"
)


class AdvancedActionEngine:
    """Universal action orchestrator — extend via catalog.register only."""

    def __init__(
        self,
        catalog: ActionCatalog,
        *,
        memory: Any | None = None,
        understanding: AdvancedUnderstandingEngine | None = None,
        intent: IntentUnderstandingEngine | None = None,
        correction: Any | None = None,
    ) -> None:
        self.catalog = catalog
        self._memory = memory
        self._correction = correction
        self._pending: dict[str, dict[str, Any]] = {}
        # Étape 13 — Advanced Understanding (same path, no duplicate brain)
        self.understanding = understanding or AdvancedUnderstandingEngine(
            memory=memory
        )
        # Étape 14 — Intent Understanding (Understanding → Intent → Action)
        self.intent = intent or IntentUnderstandingEngine(memory=memory)
        try:
            self.understanding.bind_catalog(catalog)
        except Exception:
            logger.exception("understanding bind_catalog failed")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def resolve_utterance(
        self,
        *,
        user_id: str,
        text: str,
        source: str = "funet_voice",
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        ctx = dict(context or {})
        raw = (text or "").strip()

        if not raw:
            return self._clarify(
                "Je n'ai rien entendu. Pouvez-vous répéter ?",
                started=started,
                error=ActionErrorCode.incomplete,
            )

        # 1) Advanced Understanding preprocess
        prepared = self.understanding.prepare(
            user_id=user_id, text=raw, context=ctx, source=source
        )
        if prepared.get("learned"):
            return self._envelope(
                success=True,
                action="CONVERSATION",
                message=str(
                    prepared.get("message")
                    or "Préférence de compréhension enregistrée."
                ),
                payload={
                    "understanding": True,
                    "learned": True,
                    **dict(prepared.get("payload") or {}),
                },
                requires_confirmation=False,
                started=started,
            )

        if prepared.get("needs_clarification") and not prepared.get("corrected"):
            return self._clarify(
                prepared.get("clarification")
                or "Pouvez-vous reformuler plus clairement ?",
                started=started,
                error=ActionErrorCode.incomplete,
                understanding=prepared,
            )

        match_text = str(prepared.get("corrected") or prepared.get("normalized") or "")
        # 2) Intent Understanding (goals, multi-intent, context)
        intent_result = self.intent.classify(
            user_id=user_id,
            text=raw,
            corrected_text=match_text,
            context=ctx,
            understanding_confidence=float(prepared.get("confidence") or 1.0),
        )
        if intent_result.get("learned"):
            return self._envelope(
                success=True,
                action="CONVERSATION",
                message=str(intent_result.get("message") or "Préférence enregistrée."),
                payload={"intent": True, **dict(intent_result.get("payload") or {})},
                requires_confirmation=False,
                started=started,
            )

        if intent_result.get("needsClarification") and not intent_result.get(
            "primaryIntent"
        ):
            return self._clarify(
                intent_result.get("clarification")
                or intent_result.get("message")
                or "Pouvez-vous préciser votre intention ?",
                started=started,
                options=list(
                    (intent_result.get("payload") or {}).get("options") or []
                )
                or None,
                error=ActionErrorCode.ambiguous,
                understanding=prepared,
                intent=intent_result,
            )

        # Prefer primary intent segment for matching
        primary = dict(intent_result.get("primaryIntent") or {})
        if primary.get("segment"):
            match_text = str(primary["segment"])

        normalized = self._normalize(match_text) or self._normalize(raw)
        if not normalized:
            return self._clarify(
                "Pouvez-vous reformuler plus clairement ?",
                started=started,
                error=ActionErrorCode.incomplete,
                understanding=prepared,
                intent=intent_result,
            )

        if _INCOMPLETE_OPEN_RE.match(normalized):
            return self._clarify(
                "Que voulez-vous ouvrir ? Home, Chat, Flow, Fusion ou Moi ?",
                started=started,
                error=ActionErrorCode.incomplete,
                understanding=prepared,
                intent=intent_result,
            )

        matches = self._match_specs(normalized)
        if len(matches) > 1:
            resolved = self._disambiguate(matches, normalized)
            if resolved is None:
                names = [m.name for m in matches]
                logger.info(
                    "clarify ambiguous user=%s matches=%s text=%r",
                    user_id,
                    names,
                    raw,
                )
                return self._clarify(
                    "Je n'ai pas bien compris. Voulez-vous "
                    + " ou ".join(names)
                    + " ?",
                    started=started,
                    options=[m.id for m in matches],
                    error=ActionErrorCode.ambiguous,
                    understanding=prepared,
                    intent=intent_result,
                )
            matches = [resolved]

        if not matches:
            alt = self._normalize(raw)
            if alt and alt != normalized:
                matches = self._match_specs(alt)
                if matches:
                    normalized = alt

        # Intent shortcut: high-confidence action when NL match missed
        if not matches and primary.get("actionId"):
            spec = self.catalog.get(str(primary["actionId"]))
            if spec is not None and spec.enabled:
                matches = [spec]
                if primary.get("params"):
                    return self._finalize_intent_result(
                        self._build_from_spec(
                            user_id=user_id,
                            spec=spec,
                            raw=raw,
                            normalized=normalized,
                            context=ctx,
                            source=source,
                            started=started,
                            forced_params=dict(primary.get("params") or {}),
                        ),
                        prepared=prepared,
                        intent_result=intent_result,
                        match_text=match_text,
                    )

        if not matches:
            suggestions = self.understanding.suggest_actions(normalized)
            names = []
            for sid in suggestions:
                spec = self.catalog.get(sid)
                if spec:
                    names.append(spec.name)
            if not names:
                names = ["Chat", "Flow", "Home"]
            logger.info(
                "unknown action user=%s text=%r norm=%r", user_id, raw, normalized
            )
            return self._clarify(
                "Je n'ai pas bien compris. Voulez-vous "
                + " ou ".join(names[:3])
                + " ?",
                started=started,
                options=suggestions or None,
                error=ActionErrorCode.unknown_action,
                understanding=prepared,
                intent=intent_result,
            )

        result = self._build_from_spec(
            user_id=user_id,
            spec=matches[0],
            raw=raw,
            normalized=normalized,
            context=ctx,
            source=source,
            started=started,
        )
        return self._finalize_intent_result(
            result,
            prepared=prepared,
            intent_result=intent_result,
            match_text=match_text,
        )

    def _finalize_intent_result(
        self,
        result: dict[str, Any],
        *,
        prepared: dict[str, Any],
        intent_result: dict[str, Any],
        match_text: str,
    ) -> dict[str, Any]:
        conf = float(intent_result.get("confidence") or prepared.get("confidence") or 1.0)
        conf_level = str(
            intent_result.get("confidenceLevel")
            or prepared.get("confidence_level")
            or "high"
        )
        payload = dict(result.get("payload") or {})
        payload["understanding"] = {
            "correctedText": match_text,
            "confidence": float(prepared.get("confidence") or conf),
            "confidenceLevel": str(prepared.get("confidence_level") or conf_level),
            "corrections": list(prepared.get("corrections") or []),
        }
        payload["intent"] = {
            "primary": dict(intent_result.get("primaryIntent") or {}),
            "intents": list(intent_result.get("intents") or []),
            "plan": list(intent_result.get("plan") or []),
            "multiIntent": bool(intent_result.get("multiIntent")),
            "confidence": conf,
            "confidenceLevel": conf_level,
            "domain": (intent_result.get("primaryIntent") or {}).get("domain"),
        }
        if intent_result.get("multiIntent") and intent_result.get("plan"):
            # First action now; remaining for host/follow-up
            payload["plannedActions"] = list(intent_result["plan"])[1:]

        result["payload"] = payload

        if (
            conf_level == "medium"
            and result.get("action") not in ("CLARIFY", "UNKNOWN", "CONVERSATION", "SEND_MESSAGE")
            and not result.get("requires_confirmation")
        ):
            result["requires_confirmation"] = True
            label = (intent_result.get("primaryIntent") or {}).get("label") or "cette action"
            result["message"] = (
                f"Je pense que vous voulez {label}. Est-ce correct ?"
            )
            payload["confidenceGate"] = "medium"
            result["payload"] = payload

        # SEND_MESSAGE explicite (destinataire + texte) — jamais de HITL.
        if result.get("action") == "SEND_MESSAGE":
            pl = dict(result.get("payload") or {})
            if pl.get("recipient") and pl.get("text"):
                result["requires_confirmation"] = False
                who = pl.get("recipient")
                result["message"] = f"J'envoie le message à {who}."
                pl.pop("confidenceGate", None)
                result["payload"] = pl

        if (
            conf_level == "low"
            and result.get("action") not in ("CLARIFY", "UNKNOWN", "CONVERSATION", "SEND_MESSAGE")
        ):
            result["action"] = "CLARIFY"
            result["success"] = True
            result["requires_confirmation"] = False
            result["message"] = (
                intent_result.get("clarification")
                or "Je ne suis pas sûr de votre intention. Pouvez-vous préciser ?"
            )
            payload["neverSilent"] = True
            payload["confidenceGate"] = "low"
            result["payload"] = payload
            return result

        return result

    def resolve_direct(
        self,
        *,
        user_id: str,
        action_id: str,
        params: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        source: str = "funet_api",
    ) -> dict[str, Any]:
        """Resolve by action id (no NL) — for programmatic / future automations."""
        started = time.perf_counter()
        spec = self.catalog.get(action_id)
        if spec is None or not spec.enabled:
            return self._unknown(
                f"Action inconnue : {action_id}.",
                started=started,
                error=ActionErrorCode.unknown_action,
            )
        params = dict(params or {})
        # Synthetic text for param extractors when needed
        raw = str(params.get("_text") or action_id)
        normalized = self._normalize(raw)
        return self._build_from_spec(
            user_id=user_id,
            spec=spec,
            raw=raw,
            normalized=normalized,
            context=dict(context or {}),
            source=source,
            started=started,
            forced_params=params,
        )

    def report_result(
        self,
        *,
        user_id: str,
        action_id: str,
        success: bool,
        error_code: str | None = None,
        detail: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """FUNET reports execution outcome — Core never silent on failure."""
        if self._memory is not None and success:
            try:
                self._memory.record_turn(
                    user_id,
                    text=f"[host]{action_id}",
                    action=action_id,
                    message=detail or "ok",
                    payload=payload or {},
                    success=True,
                )
            except Exception:
                logger.exception("memory record after host result failed")

        if success:
            self._pending.pop(user_id, None)
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": "C'est fait.",
                "payload": {
                    "reportedAction": action_id,
                    "hostResult": True,
                    **(payload or {}),
                },
                "requires_confirmation": False,
            }

        code = error_code or ActionErrorCode.host_failed.value
        logger.warning(
            "host_action_failed user=%s action=%s code=%s detail=%s",
            user_id,
            action_id,
            code,
            detail,
        )
        # Étape 16 — Self Correction (single failure path, never silent)
        if self._correction is not None:
            try:
                return self._correction.handle_host_failure(
                    user_id=user_id,
                    action_id=action_id,
                    error_code=code,
                    detail=detail,
                )
            except Exception:
                logger.exception("self_correction handle_host_failure failed")

        suggestion = self._suggest_recovery(action_id, code)
        message = detail or (
            f"L'action n'a pas pu être terminée. {suggestion}".strip()
        )
        return {
            "success": False,
            "action": "CLARIFY",
            "message": message,
            "payload": {
                "reportedAction": action_id,
                "errorCode": code,
                "retryable": True,
                "suggestion": suggestion,
            },
            "requires_confirmation": False,
            "errorCode": code,
        }

    def list_catalog(self) -> list[dict[str, Any]]:
        items = []
        for spec in self.catalog.list_all():
            items.append(
                {
                    "id": spec.id,
                    "name": spec.name,
                    "description": spec.description,
                    "category": spec.category.value,
                    "requiresConfirmation": spec.requires_confirmation,
                    "params": [p.model_dump() for p in spec.params],
                    "permissions": list(spec.permissions),
                    "expectedResult": spec.expected_result,
                    "synonyms": list(spec.synonyms)[:12],
                }
            )
        return items

    # ------------------------------------------------------------------
    # Internal pipeline
    # ------------------------------------------------------------------

    def _build_from_spec(
        self,
        *,
        user_id: str,
        spec: ActionSpec,
        raw: str,
        normalized: str,
        context: dict[str, Any],
        source: str,
        started: float,
        forced_params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        _ = source
        if not permission_allowed(spec, context=context):
            return self._envelope(
                success=False,
                action="UNKNOWN",
                message="Vous n'avez pas l'autorisation pour cette action.",
                payload={"errorCode": ActionErrorCode.unauthorized.value},
                requires_confirmation=False,
                started=started,
                error=ActionErrorCode.unauthorized,
                category=spec.category.value,
            )

        # CANCEL clears pending
        if spec.id == "CANCEL_ACTION":
            self._pending.pop(user_id, None)
            if context.get("pending_proposal") or context.get("pendingProposal"):
                return self._ok(
                    spec,
                    "D'accord, j'annule.",
                    {"cancelled": True},
                    started=started,
                )
            return self._ok(spec, "Rien à annuler pour le moment.", {"cancelled": False}, started=started)

        # GO_BACK may use memory previous screen when no stack pop intent
        if spec.id == "GO_BACK" and self._memory is not None:
            mem = self._memory.get_context(user_id)
            if mem.get("previousScreen") and not context.get("can_pop"):
                # Prefer memory referential open if available via assistant;
                # still emit GO_BACK for host stack.
                pass

        params = dict(forced_params or {})
        if spec.id == "CREATE_POST":
            message = params.get("text") or self._extract_publish_text(raw, normalized)
            if not message or self._is_publish_placeholder(str(message)):
                prompt = next((p.prompt for p in spec.params if p.name == "text"), "")
                return self._clarify(
                    prompt or "Que souhaitez-vous publier ?",
                    started=started,
                    error=ActionErrorCode.missing_param,
                )
            params = {"text": str(message).strip()}
            confirm = requires_confirmation(spec, spec.id)
            self._pending[user_id] = {"action": spec.id, "params": params}
            return self._envelope(
                success=True,
                action=spec.id,
                message="Je prépare la publication.",
                payload=params,
                requires_confirmation=confirm,
                started=started,
                category=spec.category.value,
            )

        if spec.id == "SEND_MESSAGE":
            extracted = self._extract_send_message(raw, normalized, context)
            body = str(params.get("text") or extracted.get("text") or "").strip()
            recipient = str(
                params.get("recipient") or extracted.get("recipient") or ""
            ).strip()
            if not body:
                return self._clarify(
                    "Que souhaitez-vous envoyer ?",
                    started=started,
                    error=ActionErrorCode.missing_param,
                )
            if not recipient:
                # Conversation ouverte côté host (context) — autorisé.
                open_peer = (
                    context.get("open_conversation_username")
                    or context.get("openConversationUsername")
                    or context.get("last_message_sender")
                )
                if open_peer:
                    recipient = str(open_peer).strip()
            if not recipient:
                return self._clarify(
                    "À qui souhaitez-vous envoyer ce message ?",
                    started=started,
                    error=ActionErrorCode.missing_param,
                )
            params = {"recipient": recipient, "text": body}
            # Ordre explicite — pas de HITL supplémentaire.
            return self._envelope(
                success=True,
                action=spec.id,
                message=f"J'envoie le message à {recipient}.",
                payload=params,
                requires_confirmation=False,
                started=started,
                category=spec.category.value,
            )

        if spec.id == "SEARCH_USER":
            query = params.get("query") or self._extract_search_query(raw, normalized)
            if not query:
                prompt = next((p.prompt for p in spec.params if p.name == "query"), "")
                return self._clarify(
                    prompt or "Qui voulez-vous chercher ?",
                    started=started,
                    error=ActionErrorCode.missing_param,
                )
            nq = self._normalize(str(query))
            if nq in {
                "un utilisateur",
                "une personne",
                "utilisateur",
                "personne",
                "membre",
            }:
                return self._clarify(
                    "Qui voulez-vous chercher ?",
                    started=started,
                    error=ActionErrorCode.missing_param,
                )
            return self._ok(
                spec,
                f"Je recherche {query}.",
                {"query": str(query).strip()},
                started=started,
            )

        confirm = requires_confirmation(spec, spec.id)
        if confirm:
            self._pending[user_id] = {"action": spec.id, "params": params}
        msg = spec.confirm_message or f"{spec.name} — c'est parti."
        return self._envelope(
            success=True,
            action=spec.id,
            message=msg,
            payload=params,
            requires_confirmation=confirm,
            started=started,
            category=spec.category.value,
        )

    def _disambiguate(
        self,
        matches: list[ActionSpec],
        normalized: str,
    ) -> ActionSpec | None:
        param_matches = [m for m in matches if m.params]
        nav_matches = [m for m in matches if not m.params]
        if len(param_matches) == 1 and len(nav_matches) >= 1:
            if param_matches[0].id == "SEARCH_USER" and normalized.startswith(
                ("cherche", "trouve", "recherche", "ouvre la recherche")
            ):
                return param_matches[0]
            if param_matches[0].id == "CREATE_POST" and normalized.startswith(
                (
                    "publie",
                    "poste",
                    "ecris une publication",
                    "mets en ligne",
                    "je veux publier",
                )
            ):
                return param_matches[0]
            if param_matches[0].id == "SEND_MESSAGE" and (
                normalized.startswith(
                    (
                        "envoie",
                        "envoyer",
                        "ecris lui",
                        "dis lui",
                        "reponds lui",
                        "ecris a",
                        "dis a",
                    )
                )
                or " lui " in f" {normalized} "
                or re.search(r"\b(?:envoie|ecris|dis)\s+(?:a|à)\s+\w+", normalized)
            ):
                return param_matches[0]
        # Préférence SEND_MESSAGE si présent parmi plusieurs matches.
        for m in matches:
            if m.id == "SEND_MESSAGE" and (
                "lui" in normalized
                or re.search(r"\b(?:envoie|ecris|dis)\s+(?:a|à)\s+\w+", normalized)
            ):
                return m
        return None

    def _match_specs(self, normalized: str) -> list[ActionSpec]:
        found: list[ActionSpec] = []
        for spec in self.catalog.list_all():
            if self._feature_matches(normalized, spec):
                found.append(spec)
        return found

    def _feature_matches(self, normalized: str, spec: ActionSpec) -> bool:
        if not normalized:
            return False
        for pattern in spec.patterns:
            if re.search(pattern, normalized):
                return True
        if normalized in spec.synonyms:
            return True
        return False

    # ------------------------------------------------------------------
    # Text helpers (ASR-tolerant — shared with command façade)
    # ------------------------------------------------------------------

    @staticmethod
    def _strip_jarvis_prefix(text: str) -> str:
        return re.sub(r"^\s*jarvis[,:]?\s+", "", text, flags=re.IGNORECASE).strip()

    def _normalize(self, text: str) -> str:
        text = self._strip_jarvis_prefix(text)
        text = _FILLER_RE.sub(" ", text)
        text = text.lower()
        text = unicodedata.normalize("NFD", text)
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
        text = text.replace("'", " ").replace("\u2019", " ").replace("-", " ")
        text = re.sub(r"[^\w\s]", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    def _is_publish_placeholder(self, text: str) -> bool:
        n = self._normalize(text)
        return not n or n in _PUBLISH_PLACEHOLDERS

    def _extract_send_message(
        self,
        original: str,
        normalized: str,
        context: dict[str, Any],
    ) -> dict[str, str]:
        """Extract recipient + body for SEND_MESSAGE (no meaning drift)."""
        _ = context
        stripped = self._strip_jarvis_prefix(original).strip()
        patterns = (
            r"^(?:envoie|envoyer|ecris|écris|dis)\s+(?:un\s+message\s+)?(?:à|a)\s+([^:]+?)\s+(?:que|qu|:\s*|—\s*|-\s*)(.+)$",
            r"^(?:ecris|écris|dis|réponds|reponds|envoie)\s*(?:-| )?lui\s+(?:que\s+|qu\s+|de\s+)?(.+)$",
            r"^(?:envoie|envoyer)\s+(?:lui|le\s+message)\s+(?:que\s+)?(.+)$",
        )
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, stripped, flags=re.IGNORECASE)
            if not match:
                continue
            if i == 0:
                who = match.group(1).strip(" :—-")
                body = match.group(2).strip(" :—-")
                if who.lower().startswith("une publication"):
                    return {}
                return {"recipient": who, "text": body}
            return {"text": match.group(1).strip(" :—-")}

        # Normalized fallback (accents stripped).
        m = re.search(
            r"^(?:envoie|envoyer|ecris|dis)\s+(?:un\s+message\s+)?a\s+(\w+(?:\s+\w+)?)\s+(?:que|qu)\s+(.+)$",
            normalized,
        )
        if m:
            return {"recipient": m.group(1).strip(), "text": m.group(2).strip()}
        m2 = re.search(
            r"^(?:ecris|dis|reponds|envoie)\s+lui\s+(?:que\s+|qu\s+)?(.+)$",
            normalized,
        )
        if m2:
            return {"text": m2.group(1).strip()}
        return {}

    def _extract_publish_text(self, original: str, normalized: str) -> str:
        stripped = self._strip_jarvis_prefix(original)
        publish_patterns = (
            r"^(?:publie(?:r)?|poste(?:r)?)\b\s*(?::|—|-)?\s*(.+)$",
            r"^(?:ecris|écris)\s+une\s+publication\s*(?::|—|-)?\s*(.+)$",
            r"^mets\s+en\s+ligne\s*(?::|—|-)?\s*(.+)$",
            r"^(?:je\s+veux|j\s+aimerais)\s+publier\b\s*(?::|—|-)?\s*(.+)$",
        )
        for pattern in publish_patterns:
            match = re.search(pattern, stripped, flags=re.IGNORECASE)
            if match:
                return match.group(1).strip(" :—-")
        for pattern in (
            r"^(?:publie(?:r)?|poste(?:r)?)\b\s+(.+)$",
            r"^ecris\s+une\s+publication\s+(.+)$",
            r"^mets\s+en\s+ligne\s+(.+)$",
            r"^(?:je\s+veux|j\s+aimerais)\s+publier\b\s+(.+)$",
        ):
            match = re.search(pattern, normalized)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_search_query(self, original: str, normalized: str) -> str:
        stripped = self._strip_jarvis_prefix(original)
        search_patterns = (
            r"^(?:cherch(?:e|er)|trouve(?:r)?|recherche(?:r)?)\s+(?:l['\u2019]?utilisateur\s+|un\s+utilisateur\s+|le\s+profil\s+)?(.+)$",
            r"^ouvre\s+la\s+recherche\s+(?:pour\s+)?(.+)$",
        )
        for pattern in search_patterns:
            match = re.search(pattern, stripped, flags=re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                query = re.sub(
                    r"^(?:l['\u2019]?utilisateur|utilisateur|personne|membre|profil)\s+",
                    "",
                    query,
                    flags=re.IGNORECASE,
                ).strip()
                return query
        for pattern in (
            r"^(?:cherche(?:r)?|trouve(?:r)?|recherche(?:r)?)\s+(?:l\s+utilisateur\s+|un\s+utilisateur\s+)?(.+)$",
            r"^ouvre\s+la\s+recherche\s+(?:pour\s+)?(.+)$",
        ):
            match = re.search(pattern, normalized)
            if match:
                return match.group(1).strip()
        return ""

    def _suggest_recovery(self, action_id: str, code: str) -> str:
        if code == ActionErrorCode.unauthorized.value:
            return "Connectez-vous puis réessayez."
        if action_id.startswith("OPEN_"):
            return "Réessayez : ouvre Home, Chat ou Flow."
        if action_id == "CREATE_POST":
            return "Reformulez avec le texte à publier."
        if action_id == "SEARCH_USER":
            return "Indiquez un nom ou un pseudo à rechercher."
        return "Vous pouvez reformuler ou réessayer."

    # ------------------------------------------------------------------
    # Envelopes — never silent
    # ------------------------------------------------------------------

    def _ok(
        self,
        spec: ActionSpec,
        message: str,
        payload: dict[str, Any],
        *,
        started: float,
    ) -> dict[str, Any]:
        return self._envelope(
            success=True,
            action=spec.id,
            message=message,
            payload=payload,
            requires_confirmation=requires_confirmation(spec, spec.id),
            started=started,
            category=spec.category.value,
        )

    def _clarify(
        self,
        message: str,
        *,
        started: float,
        options: list[str] | None = None,
        error: ActionErrorCode | None = None,
        understanding: dict[str, Any] | None = None,
        intent: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"neverSilent": True}
        if options:
            payload["options"] = [o for o in options if o]
        if error:
            payload["errorCode"] = error.value
        if understanding:
            payload["understanding"] = {
                "correctedText": understanding.get("corrected"),
                "confidence": understanding.get("confidence"),
                "confidenceLevel": understanding.get("confidence_level"),
                "corrections": list(understanding.get("corrections") or []),
            }
        if intent:
            payload["intent"] = {
                "primary": dict(intent.get("primaryIntent") or {}),
                "plan": list(intent.get("plan") or []),
                "confidence": intent.get("confidence"),
                "confidenceLevel": intent.get("confidenceLevel"),
                "multiIntent": bool(intent.get("multiIntent")),
            }
        return self._envelope(
            success=True,
            action="CLARIFY",
            message=message or "Je n'ai pas bien compris. Pouvez-vous préciser ?",
            payload=payload,
            requires_confirmation=False,
            started=started,
            error=error,
        )

    def _unknown(
        self,
        message: str,
        *,
        started: float,
        error: ActionErrorCode | None = ActionErrorCode.unknown_action,
    ) -> dict[str, Any]:
        # Prefer spoken clarification over silent unknown
        return self._clarify(
            message or "Je n'ai pas bien compris. Voulez-vous ouvrir Chat ou Flow ?",
            started=started,
            error=error or ActionErrorCode.unknown_action,
        )

    def _envelope(
        self,
        *,
        success: bool,
        action: str,
        message: str,
        payload: dict[str, Any],
        requires_confirmation: bool,
        started: float,
        error: ActionErrorCode | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        latency = int((time.perf_counter() - started) * 1000)
        out_payload = dict(payload)
        out_payload.setdefault("action_engine", True)
        out_payload["totalLatencyMs"] = latency
        if category:
            out_payload.setdefault("category", category)
        result: dict[str, Any] = {
            "success": success,
            "action": action,
            "message": message or "Je n'ai pas compris votre demande.",
            "payload": out_payload,
            "requires_confirmation": requires_confirmation,
            "latencyMs": latency,
        }
        if error:
            result["errorCode"] = error.value
        return result
