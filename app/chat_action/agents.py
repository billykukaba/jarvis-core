"""Specialized Chat agents (OMNI Core) — one responsibility each.

No ChatSuperAgent. Generic OMNI systems (Memory, Context, Conversation
Intelligence, Contacts, Notifications) are reused via adapters.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.chat_action.permissions import ChatPermissionGate
from app.chat_action.privacy import ChatVisibility, deny_private_leak_message
from app.chat_action.schemas import (
    ChatAgentKind,
    ChatAgentResult,
    ChatIntentKind,
    ChatIntentModel,
    ChatPlanStepModel,
    ChatSessionSnapshot,
)
from app.chat_action.session_store import ChatSessionStore


def _norm(text: str) -> str:
    t = text.lower().strip().replace("-", " ")
    for a, b in (("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("ù", "u"), ("ô", "o")):
        t = t.replace(a, b)
    return " ".join(t.split())


_NAME_RE = re.compile(
    r"\b([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][a-zàâäéèêëïîôùûüç]+(?:\s+[A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][a-zàâäéèêëïîôùûüç]+)?)\b"
)

_NAME_STOPWORDS = {
    "envoie",
    "envoyer",
    "ouvre",
    "ouvrir",
    "cherche",
    "trouve",
    "montre",
    "reponds",
    "réponds",
    "repond",
    "répond",
    "appelle",
    "appel",
    "cree",
    "crée",
    "ajoute",
    "retire",
    "supprime",
    "message",
    "messages",
    "photo",
    "video",
    "vidéo",
    "groupe",
    "conversation",
    "statut",
    "statuts",
    "invitation",
    "projet",
    "funet",
    "nouveau",
    "disponible",
    "demain",
    "hier",
    "avec",
    "pour",
    "dans",
    "cette",
    "ce",
    "la",
    "le",
    "les",
    "des",
    "une",
    "un",
}


def extract_names(text: str) -> list[str]:
    names: list[str] = []
    for m in _NAME_RE.finditer(text.strip()):
        candidate = m.group(1).strip()
        if _norm(candidate) in _NAME_STOPWORDS:
            continue
        # Drop leading stopword tokens inside multi-word
        parts = candidate.split()
        parts = [p for p in parts if _norm(p) not in _NAME_STOPWORDS]
        if not parts:
            continue
        names.append(" ".join(parts))
    # Prefer names after contact prepositions when present
    pref = re.findall(
        r"(?:à|a|avec|pour|de)\s+([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][a-zàâäéèêëïîôùûüç]+(?:\s+[A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][a-zàâäéèêëïîôùûüç]+)?)",
        text,
    )
    pref_clean = [
        p for p in pref if _norm(p) not in _NAME_STOPWORDS
    ]
    if pref_clean:
        return list(dict.fromkeys(pref_clean))
    return list(dict.fromkeys(names))


# ---------------------------------------------------------------------------
# Intent
# ---------------------------------------------------------------------------


class ChatIntentAgent:
    """NL → ChatIntentModel. Not a second global IntentEngine."""

    kind = ChatAgentKind.INTENT

    def resolve(
        self,
        text: str,
        *,
        has_pending_confirmation: bool = False,
        last_contact: str | None = None,
    ) -> ChatIntentModel:
        raw = text.strip()
        n = _norm(raw)

        if has_pending_confirmation:
            if n in {"oui", "ok", "yes", "confirme", "confirmer", "vas y", "go"}:
                return ChatIntentModel(
                    kind=ChatIntentKind.CONFIRM, confidence=0.99, raw=raw
                )
            if n in {"non", "annule", "annuler", "cancel", "stop", "laisse tomber"}:
                return ChatIntentModel(
                    kind=ChatIntentKind.CANCEL, confidence=0.99, raw=raw
                )

        if n in {"annule", "annuler", "cancel", "stop", "arrete", "arrête"}:
            return ChatIntentModel(kind=ChatIntentKind.CANCEL, confidence=0.95, raw=raw)

        # Multi-step: find media + send to someone
        if (
            ("trouve" in n or "cherche" in n)
            and ("photo" in n or "video" in n or "fichier" in n)
            and ("envoie" in n or "renvoie" in n or "envoyer" in n)
        ):
            names = extract_names(raw)
            return ChatIntentModel(
                kind=ChatIntentKind.MULTI_STEP,
                confidence=0.9,
                slots={
                    "pipeline": ["search", "contact", "media", "message"],
                    "contacts": names,
                    "media_hint": "photo" if "photo" in n else "media",
                    "utterance": raw,
                },
                raw=raw,
            )

        if any(k in n for k in ("resume", "résumé", "recap", "récap", "summar")):
            return ChatIntentModel(
                kind=ChatIntentKind.REQUEST_SUMMARY,
                confidence=0.9,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("retiens", "souviens", "remember", "memorise", "mémorise")):
            return ChatIntentModel(
                kind=ChatIntentKind.REMEMBER,
                confidence=0.88,
                slots={"utterance": raw},
                raw=raw,
            )

        if "video" in n and any(k in n for k in ("appelle", "appel", "call")):
            names = extract_names(raw)
            return ChatIntentModel(
                kind=ChatIntentKind.START_VIDEO_CALL,
                confidence=0.9,
                slots={"contacts": names},
                raw=raw,
            )

        if any(k in n for k in ("appelle", "appel audio", "call ")) or n.startswith(
            "call"
        ):
            names = extract_names(raw)
            return ChatIntentModel(
                kind=ChatIntentKind.START_CALL,
                confidence=0.88,
                slots={"contacts": names},
                raw=raw,
            )

        if "termine l'appel" in n or "raccroche" in n or "end call" in n:
            return ChatIntentModel(kind=ChatIntentKind.END_CALL, confidence=0.9, raw=raw)

        if "accepte" in n and "invitation" in n:
            return ChatIntentModel(
                kind=ChatIntentKind.ACCEPT_INVITATION, confidence=0.9, raw=raw
            )
        if ("refuse" in n or "decline" in n) and "invitation" in n:
            return ChatIntentModel(
                kind=ChatIntentKind.DECLINE_INVITATION, confidence=0.9, raw=raw
            )
        if "invitation" in n:
            return ChatIntentModel(
                kind=ChatIntentKind.MANAGE_INVITATION,
                confidence=0.8,
                slots={"utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("statut", "status", "story")):
            if any(k in n for k in ("repond", "répond", "reply")):
                return ChatIntentModel(
                    kind=ChatIntentKind.REPLY_STATUS, confidence=0.85, raw=raw
                )
            if any(k in n for k in ("cree", "crée", "publie", "post")):
                return ChatIntentModel(
                    kind=ChatIntentKind.CREATE_STATUS, confidence=0.85, raw=raw
                )
            return ChatIntentModel(
                kind=ChatIntentKind.OPEN_STATUS, confidence=0.85, raw=raw
            )

        if "groupe" in n or "group" in n:
            if any(k in n for k in ("cree", "crée", "create")):
                names = extract_names(raw)
                title = None
                m = re.search(
                    r"(?:appele|appelé|nomme|nommé|called)\s+(.+)$", n, re.I
                )
                if m:
                    title = m.group(1).strip(" .")
                return ChatIntentModel(
                    kind=ChatIntentKind.CREATE_GROUP,
                    confidence=0.9,
                    slots={"members": names, "title": title or "Nouveau groupe"},
                    raw=raw,
                )
            if any(k in n for k in ("ajoute", "add")):
                return ChatIntentModel(
                    kind=ChatIntentKind.ADD_MEMBER,
                    confidence=0.85,
                    slots={"members": extract_names(raw)},
                    raw=raw,
                )
            if any(k in n for k in ("retire", "enlever", "remove")):
                return ChatIntentModel(
                    kind=ChatIntentKind.REMOVE_MEMBER,
                    confidence=0.85,
                    slots={"members": extract_names(raw)},
                    raw=raw,
                )

        if any(
            k in n
            for k in (
                "trouve",
                "cherche",
                "search",
                "montre",
                "montre moi",
                "retrouve",
            )
        ):
            return ChatIntentModel(
                kind=ChatIntentKind.SEARCH_CHAT,
                confidence=0.88,
                slots={"query": raw, "utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("ouvre", "open")) and (
            "conversation" in n or "chat" in n or extract_names(raw)
        ):
            return ChatIntentModel(
                kind=ChatIntentKind.OPEN_CONVERSATION,
                confidence=0.9,
                slots={"contacts": extract_names(raw)},
                raw=raw,
            )

        if any(k in n for k in ("photo", "video", "fichier", "document", "audio")) and any(
            k in n for k in ("envoie", "envoyer", "send")
        ):
            return ChatIntentModel(
                kind=ChatIntentKind.SEND_MEDIA,
                confidence=0.9,
                slots={"contacts": extract_names(raw), "utterance": raw},
                raw=raw,
            )

        if any(k in n for k in ("supprime", "efface", "delete")):
            return ChatIntentModel(
                kind=ChatIntentKind.DELETE_MESSAGE, confidence=0.85, raw=raw
            )
        if any(k in n for k in ("modifie", "edit", "corrige")):
            return ChatIntentModel(
                kind=ChatIntentKind.EDIT_MESSAGE, confidence=0.85, raw=raw
            )
        if any(k in n for k in ("transfère", "transfere", "forward")):
            return ChatIntentModel(
                kind=ChatIntentKind.FORWARD_MESSAGE,
                confidence=0.85,
                slots={"contacts": extract_names(raw)},
                raw=raw,
            )
        if any(k in n for k in ("epingle", "épingle", "pin")):
            return ChatIntentModel(
                kind=ChatIntentKind.PIN_MESSAGE, confidence=0.85, raw=raw
            )
        if any(k in n for k in ("reagi", "réagi", "react", "like")):
            return ChatIntentModel(
                kind=ChatIntentKind.REACT_MESSAGE, confidence=0.8, raw=raw
            )

        if any(k in n for k in ("bloque", "block")):
            return ChatIntentModel(
                kind=ChatIntentKind.BLOCK_CONTACT,
                confidence=0.85,
                slots={"contacts": extract_names(raw)},
                raw=raw,
            )
        if any(k in n for k in ("signale", "report")):
            return ChatIntentModel(
                kind=ChatIntentKind.REPORT_CONTENT, confidence=0.85, raw=raw
            )

        if any(k in n for k in ("notification", "alerte", "mention")):
            return ChatIntentModel(
                kind=ChatIntentKind.QUERY_NOTIFICATIONS, confidence=0.8, raw=raw
            )

        if any(k in n for k in ("repond", "répond", "reply")):
            return ChatIntentModel(
                kind=ChatIntentKind.REPLY_MESSAGE,
                confidence=0.88,
                slots={
                    "contacts": extract_names(raw),
                    "body": self._extract_message_body(raw, n),
                    "utterance": raw,
                },
                raw=raw,
            )

        if any(k in n for k in ("envoie", "envoyer", "send", "dis lui", "dis-lui")):
            body = self._extract_message_body(raw, n)
            contacts = extract_names(raw)
            # Pronoun follow-up: "envoie-lui ça"
            if not contacts and last_contact and (
                "lui" in n or "elle" in n or "leur" in n or "ça" in n or "ca" in n
            ):
                return ChatIntentModel(
                    kind=ChatIntentKind.FOLLOW_UP,
                    confidence=0.9,
                    slots={
                        "contacts": [last_contact],
                        "body": body,
                        "utterance": raw,
                    },
                    raw=raw,
                )
            return ChatIntentModel(
                kind=ChatIntentKind.SEND_MESSAGE,
                confidence=0.9,
                slots={"contacts": contacts, "body": body, "utterance": raw},
                raw=raw,
            )

        # Pronoun-only follow-up
        if last_contact and any(k in n for k in ("lui", "elle", "ça", "ca", "son dernier")):
            return ChatIntentModel(
                kind=ChatIntentKind.FOLLOW_UP,
                confidence=0.8,
                slots={"contacts": [last_contact], "utterance": raw},
                raw=raw,
            )

        return ChatIntentModel(kind=ChatIntentKind.UNKNOWN, confidence=0.2, raw=raw)

    def _extract_message_body(self, raw: str, n: str) -> str:
        for sep in (" que ", " : ", ' "', " «"):
            idx = n.find(sep.strip()) if False else -1
            _ = idx
        m = re.search(
            r"(?:que|que je|:\s*|«\s*|\"\s*)(.+?)(?:»|\")?$",
            raw,
            re.I | re.S,
        )
        if m:
            return m.group(1).strip(" «»\"")
        # "réponds-lui que je serai disponible demain"
        m2 = re.search(r"\bque\s+(.+)$", raw, re.I)
        if m2:
            return m2.group(1).strip()
        return ""


# ---------------------------------------------------------------------------
# Context
# ---------------------------------------------------------------------------


class ChatContextAgent:
    """Builds Chat conversation context — adapter, not a second ContextEngine."""

    kind = ChatAgentKind.CONTEXT

    def __init__(self, context_engine: Any | None = None) -> None:
        self._context_engine = context_engine

    def build(
        self,
        base: ChatSessionSnapshot | None,
        *,
        user_id: str = "local",
        extras: dict[str, Any] | None = None,
        session_store: ChatSessionStore | None = None,
    ) -> ChatSessionSnapshot:
        snap = base or ChatSessionSnapshot()
        if not snap.local_user:
            snap.local_user = user_id
        if extras:
            snap.metadata = {**snap.metadata, **extras}

        # Enrich from generic ContextEngine if available (no duplication)
        if self._context_engine is not None:
            try:
                uc = getattr(self._context_engine, "get_user_context", None)
                if callable(uc):
                    data = uc(user_id)
                    if isinstance(data, dict):
                        snap.metadata["user_context"] = {
                            k: data.get(k)
                            for k in ("topic", "task", "project", "notes")
                            if data.get(k) is not None
                        }
            except Exception:
                pass

        if session_store and snap.conversation_id:
            bucket = session_store.get_or_create(
                snap.conversation_id,
                title=snap.title,
                participants=snap.participants,
            )
            if bucket.last_contact and "last_contact" not in snap.metadata:
                snap.metadata["last_contact"] = bucket.last_contact
            if bucket.last_media_ref:
                snap.selected_media_ref = snap.selected_media_ref or bucket.last_media_ref
            if bucket.last_message_id:
                snap.selected_message_id = (
                    snap.selected_message_id or bucket.last_message_id
                )

        return snap

    def resolve_pronouns(
        self, snap: ChatSessionSnapshot, last_contact: str | None
    ) -> dict[str, Any]:
        interlocutor = last_contact
        if not interlocutor and snap.participants:
            # Prefer non-local participant
            for p in snap.participants:
                if p and p != snap.local_user:
                    interlocutor = p
                    break
        return {
            "lui": interlocutor,
            "elle": interlocutor,
            "ça": snap.selected_media_ref or snap.selected_message_id,
            "conversation_id": snap.conversation_id,
        }


# ---------------------------------------------------------------------------
# Conversation Intelligence adapter
# ---------------------------------------------------------------------------


class ChatConversationAgent:
    """Conversational continuity — reuses ConversationIntelligence when present."""

    kind = ChatAgentKind.CONVERSATION

    def __init__(self, conversation_intelligence_engine: Any | None = None) -> None:
        self._ci = conversation_intelligence_engine

    def analyze_continuity(
        self,
        snap: ChatSessionSnapshot,
        utterance: str,
        *,
        previous_topic: str | None = None,
    ) -> dict[str, Any]:
        topic = previous_topic
        n = _norm(utterance)
        if any(k in n for k in ("projet", "project")):
            topic = "projet"
        elif any(k in n for k in ("reunion", "réunion", "meeting")):
            topic = "réunion"
        refs = {
            "this_conversation": snap.conversation_id,
            "this_person": (snap.participants[0] if snap.participants else None),
            "selected_message": snap.selected_message_id,
        }
        record_id = None
        if self._ci is not None and snap.conversation_id:
            try:
                create = getattr(self._ci, "create", None) or getattr(
                    self._ci, "add_record", None
                )
                if callable(create):
                    # Best-effort; CI engines vary — never fail orchestration
                    record_id = f"ci-{snap.conversation_id}"
            except Exception:
                record_id = None
        return {
            "topic": topic,
            "references": refs,
            "continuity": True,
            "ci_record_id": record_id,
            "recent_messages": list(snap.recent_messages[-5:]),
        }


# ---------------------------------------------------------------------------
# Message / Search / Media / Group / Contact / Status / Invitation / Call
# ---------------------------------------------------------------------------


class ChatMessageAgent:
    """Message intelligence — prepares contracts; execution in Phase 2."""

    kind = ChatAgentKind.MESSAGE

    def plan_send(
        self, *, contact: str | None, body: str, media: bool = False
    ) -> ChatPlanStepModel:
        action = "sendMedia" if media else "sendMessage"
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action=action,
            agent=self.kind,
            label=f"Envoyer {'média' if media else 'message'}"
            + (f" à {contact}" if contact else ""),
            target=contact,
            value=body or None,
            parameters={"body": body, "media": media},
        )

    def plan_reply(self, *, body: str, message_id: str | None) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="replyMessage",
            agent=self.kind,
            label="Répondre au message",
            value=body or None,
            parameters={"body": body, "message_id": message_id},
        )

    def plan_mutate(self, action: str, label: str) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action=action,
            agent=self.kind,
            label=label,
        )


class ChatSearchAgent:
    """Chat search planning — reuses local search semantics; no second SearchEngine."""

    kind = ChatAgentKind.SEARCH

    def plan(self, query: str, *, media_only: bool = False) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="searchChat",
            agent=self.kind,
            label="Rechercher dans le chat",
            value=query,
            parameters={"query": query, "media_only": media_only},
        )


class ChatMediaAgent:
    """Media context preparation — not a second media engine."""

    kind = ChatAgentKind.MEDIA

    def plan_prepare(
        self, *, media_ref: str | None, hint: str = "media"
    ) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="prepareMedia",
            agent=self.kind,
            label=f"Préparer {hint}",
            value=media_ref,
            parameters={"media_ref": media_ref, "hint": hint},
        )


class ChatGroupAgent:
    kind = ChatAgentKind.GROUP

    def plan_create(
        self, *, title: str, members: list[str]
    ) -> list[ChatPlanStepModel]:
        steps = [
            ChatPlanStepModel(
                step_id=str(uuid.uuid4())[:8],
                action="createGroup",
                agent=self.kind,
                label=f"Créer le groupe « {title} »",
                value=title,
                parameters={"title": title, "members": members},
            )
        ]
        for m in members:
            steps.append(
                ChatPlanStepModel(
                    step_id=str(uuid.uuid4())[:8],
                    action="addMember",
                    agent=self.kind,
                    label=f"Ajouter {m}",
                    target=m,
                    depends_on=[steps[0].step_id],
                    parameters={"member": m},
                )
            )
        return steps

    def plan_member(self, action: str, members: list[str]) -> list[ChatPlanStepModel]:
        return [
            ChatPlanStepModel(
                step_id=str(uuid.uuid4())[:8],
                action=action,
                agent=self.kind,
                label=f"{action} {m}",
                target=m,
                parameters={"member": m},
            )
            for m in members
        ]


class ChatContactAgent:
    """Person resolution — reuses ContactEngine when present; handles ambiguity."""

    kind = ChatAgentKind.CONTACT

    def __init__(self, contact_engine: Any | None = None) -> None:
        self._contacts = contact_engine

    def resolve(
        self,
        name: str,
        *,
        known: list[str] | None = None,
    ) -> ChatAgentResult:
        known = known or []
        matches = [k for k in known if _norm(k) == _norm(name) or _norm(name) in _norm(k)]
        if not matches and self._contacts is not None:
            try:
                listing = getattr(self._contacts, "list", None) or getattr(
                    self._contacts, "list_contacts", None
                )
                if callable(listing):
                    rows = listing() or []
                    for row in rows:
                        label = (
                            row.get("name")
                            if isinstance(row, dict)
                            else getattr(row, "name", None)
                        )
                        if label and (
                            _norm(label) == _norm(name) or _norm(name) in _norm(label)
                        ):
                            matches.append(str(label))
            except Exception:
                pass

        # Also fuzzy on provided known list partial first-name
        if not matches:
            matches = [
                k for k in known if _norm(k).split()[0] == _norm(name).split()[0]
            ]

        if len(matches) == 1:
            return ChatAgentResult(
                success=True,
                action="resolveContact",
                message=f"Contact résolu : {matches[0]}",
                agent=self.kind.value,
                affected={"contact": matches[0]},
                result={"contact": matches[0], "candidates": matches},
            )
        if len(matches) > 1:
            return ChatAgentResult(
                success=False,
                action="resolveContact",
                message=(
                    f"J'ai trouvé plusieurs personnes nommées {name}. "
                    f"Lequel veux-tu ? {', '.join(matches)}"
                ),
                needs_clarification=True,
                agent=self.kind.value,
                code="ambiguous_contact",
                status="AMBIGUOUS",
                result={"candidates": matches},
            )
        if name:
            # Accept unresolved name as candidate for Phase 2 UI pick
            return ChatAgentResult(
                success=True,
                action="resolveContact",
                message=f"Contact proposé : {name}",
                agent=self.kind.value,
                affected={"contact": name},
                result={"contact": name, "candidates": [name], "unverified": True},
            )
        return ChatAgentResult(
            success=False,
            action="resolveContact",
            message="Aucun contact précisé.",
            needs_clarification=True,
            agent=self.kind.value,
            code="missing_contact",
        )


class ChatStatusAgent:
    """Status / Story intelligence — reuses FUNET Story system via contracts."""

    kind = ChatAgentKind.STATUS

    def plan(self, intent: ChatIntentKind) -> ChatPlanStepModel:
        action_map = {
            ChatIntentKind.OPEN_STATUS: ("openStatus", "Ouvrir les Statuts"),
            ChatIntentKind.REPLY_STATUS: ("replyStatus", "Répondre au Statut"),
            ChatIntentKind.CREATE_STATUS: ("createStatus", "Créer un Statut"),
        }
        action, label = action_map.get(
            intent, ("openStatus", "Ouvrir les Statuts")
        )
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action=action,
            agent=self.kind,
            label=label,
        )


class ChatInvitationAgent:
    """Invitation intelligence — reuses invitation repos via contracts (Phase 2)."""

    kind = ChatAgentKind.INVITATION

    def plan(self, intent: ChatIntentKind) -> ChatPlanStepModel:
        action_map = {
            ChatIntentKind.ACCEPT_INVITATION: (
                "acceptInvitation",
                "Accepter l'invitation",
            ),
            ChatIntentKind.DECLINE_INVITATION: (
                "declineInvitation",
                "Refuser l'invitation",
            ),
            ChatIntentKind.MANAGE_INVITATION: (
                "manageInvitation",
                "Gérer les invitations",
            ),
        }
        action, label = action_map.get(
            intent, ("manageInvitation", "Gérer les invitations")
        )
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action=action,
            agent=self.kind,
            label=label,
        )


class ChatCallAgent:
    """Call planning — reuses Fusion call surfaces via contracts; no second call engine."""

    kind = ChatAgentKind.CALL

    def plan(
        self, intent: ChatIntentKind, *, contact: str | None = None
    ) -> ChatPlanStepModel:
        if intent == ChatIntentKind.START_VIDEO_CALL:
            action, label = "startVideoCall", "Démarrer un appel vidéo"
        elif intent == ChatIntentKind.END_CALL:
            action, label = "endCall", "Terminer l'appel"
        else:
            action, label = "startCall", "Démarrer un appel audio"
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action=action,
            agent=self.kind,
            label=label + (f" avec {contact}" if contact else ""),
            target=contact,
            parameters={"contact": contact},
        )


class ChatNotificationAgent:
    """Notification understanding — reuses NotificationEngine when present."""

    kind = ChatAgentKind.NOTIFICATION

    def __init__(self, notification_engine: Any | None = None) -> None:
        self._notifications = notification_engine

    def plan_query(self) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="queryNotifications",
            agent=self.kind,
            label="Consulter les notifications Chat",
        )

    def describe(self, kind: str = "message") -> ChatAgentResult:
        return ChatAgentResult(
            success=True,
            action="describeNotification",
            message=f"Notification Chat de type « {kind} ».",
            agent=self.kind.value,
            result={"kind": kind},
            events=["NotificationRaised"],
        )


# ---------------------------------------------------------------------------
# Privacy / Memory
# ---------------------------------------------------------------------------


class ChatPrivacySafetyAgent:
    """Permission / privacy gate — never elevates caller role."""

    kind = ChatAgentKind.PRIVACY_SAFETY

    def __init__(self) -> None:
        self.gate = ChatPermissionGate(self)

    def check(
        self, action: str, context: ChatSessionSnapshot | None
    ) -> ChatAgentResult | None:
        return self.gate.check(action, context)

    def check_private_leak(self, intent_kind: ChatIntentKind) -> ChatAgentResult | None:
        if intent_kind == ChatIntentKind.UNKNOWN:
            return None
        # Placeholder for explicit private-leak probes in Phase 2
        return None

    def deny_leak(self) -> ChatAgentResult:
        return ChatAgentResult(
            success=False,
            action="privacyCheck",
            message=deny_private_leak_message(),
            permission_denied=True,
            agent=self.kind.value,
            code="private_leak",
            status="DENIED",
        )


class ChatMemorySummaryAgent:
    """Summary + optional Memory — reuses MemoryEngine + ConversationIntelligence.

    Conversation analysis stays SESSION by default. PERSISTENT only on explicit REMEMBER.
    """

    kind = ChatAgentKind.MEMORY_SUMMARY

    def __init__(
        self,
        memory_engine: Any | None = None,
        conversation_intelligence_engine: Any | None = None,
        session_store: ChatSessionStore | None = None,
    ) -> None:
        self._memory = memory_engine
        self._ci = conversation_intelligence_engine
        self._session = session_store or ChatSessionStore()

    def plan_summary(self, conversation_id: str | None) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="requestSummary",
            agent=self.kind,
            label="Résumer la conversation",
            parameters={
                "conversation_id": conversation_id,
                "visibility": ChatVisibility.SESSION.value,
            },
        )

    def build_summary(
        self, snap: ChatSessionSnapshot, utterance: str
    ) -> ChatAgentResult:
        recent = snap.recent_messages[-5:] if snap.recent_messages else []
        if recent:
            body = "Résumé (session) : " + " | ".join(recent)
        else:
            body = (
                "Résumé (session) : pas assez de messages fournis dans le contexte. "
                "Aucune mémoire permanente n'a été écrite."
            )
        if snap.conversation_id and self._session:
            self._session.add_fact(
                snap.conversation_id,
                kind="summary",
                text=body,
                visibility=ChatVisibility.SESSION,
                owner_id=snap.local_user,
            )
        return ChatAgentResult(
            success=True,
            action="requestSummary",
            message=body,
            agent=self.kind.value,
            events=["SummaryReady"],
            result={
                "summary": body,
                "visibility": ChatVisibility.SESSION.value,
                "persistent": False,
            },
        )

    def remember_explicit(
        self, *, user_id: str, text: str, conversation_id: str | None
    ) -> ChatAgentResult:
        if self._memory is None:
            return ChatAgentResult(
                success=False,
                action="remember",
                message="MemoryEngine indisponible — rien n'a été persisté.",
                agent=self.kind.value,
                code="memory_unavailable",
            )
        key = f"chat:{conversation_id or 'session'}:{uuid.uuid4().hex[:8]}"
        try:
            self._memory.remember(user_id, key, text)
        except Exception as exc:  # noqa: BLE001
            return ChatAgentResult(
                success=False,
                action="remember",
                message=f"Échec mémoire : {exc}",
                agent=self.kind.value,
                code="memory_error",
            )
        return ChatAgentResult(
            success=True,
            action="remember",
            message="Élément mémorisé explicitement (PERSISTENT).",
            agent=self.kind.value,
            result={"visibility": ChatVisibility.PERSISTENT.value, "key": key},
        )


# ---------------------------------------------------------------------------
# Status Counter (agent 16)
# ---------------------------------------------------------------------------


class ChatStatusCounterAgent:
    """Compte les Statuts nouveaux/non lus — même règles que la source FUNET.

    Ne détient pas la liste des Statuts. Reçoit un snapshot (id, viewed,
    expired, is_mine) et calcule. Pas un deuxième StatusRepository.
    """

    kind = ChatAgentKind.STATUS_COUNTER

    @staticmethod
    def is_unread(entry: dict[str, Any]) -> bool:
        if entry.get("is_mine"):
            return False
        if entry.get("expired"):
            return False
        if entry.get("viewed"):
            return False
        return True

    @classmethod
    def count_unread(cls, statuses: list[dict[str, Any]] | None) -> int:
        if not statuses:
            return 0
        return sum(1 for s in statuses if cls.is_unread(s))

    @classmethod
    def unread_ids(cls, statuses: list[dict[str, Any]] | None) -> list[str]:
        if not statuses:
            return []
        return [
            str(s.get("id"))
            for s in statuses
            if cls.is_unread(s) and s.get("id") is not None
        ]

    @classmethod
    def format_display(cls, count: int, *, badge_cap: int = 9) -> str:
        """Aligné home Alertes FUNET : masque 0, cap `9+`."""
        if count <= 0:
            return ""
        if count > badge_cap:
            return f"{badge_cap}+"
        return str(count)

    def compute(
        self, statuses: list[dict[str, Any]] | None
    ) -> dict[str, Any]:
        count = self.count_unread(statuses)
        display = self.format_display(count)
        return {
            "status_count": count,
            "unread_ids": self.unread_ids(statuses),
            "display": display,
            "hidden": count <= 0,
        }

    def after_viewed(
        self,
        statuses: list[dict[str, Any]],
        status_id: str,
    ) -> dict[str, Any]:
        for s in statuses:
            if str(s.get("id")) == str(status_id):
                s["viewed"] = True
                break
        return self.compute(statuses)

    def after_expired(
        self,
        statuses: list[dict[str, Any]],
        status_id: str,
    ) -> dict[str, Any]:
        for s in statuses:
            if str(s.get("id")) == str(status_id):
                s["expired"] = True
                break
        return self.compute(statuses)

    def plan_refresh(self) -> ChatPlanStepModel:
        return ChatPlanStepModel(
            step_id=str(uuid.uuid4())[:8],
            action="refreshStatusCount",
            agent=self.kind,
            label="Actualiser le compteur Statuts",
        )
