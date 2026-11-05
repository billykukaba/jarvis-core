"""Specialized Fusion agents (OMNI Core) — one responsibility each.

No FusionSuperAgent. Generic OMNI systems (Memory, Conversation Intelligence)
are reused via adapters — never duplicated.
"""

from __future__ import annotations

import re
from typing import Any

from app.fusion_action.schemas import (
    FusionActionRequest,
    FusionActionResultModel,
    FusionAgentKind,
    FusionEventKind,
    FusionIntentKind,
    FusionIntentModel,
    FusionPlanStepModel,
    FusionSessionSnapshot,
)


def _norm(text: str) -> str:
    t = text.lower().strip().replace("-", " ")
    for a, b in (("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("ù", "u"), ("ô", "o")):
        t = t.replace(a, b)
    return " ".join(t.split())


def can_manage_rooms(role: str) -> bool:
    return role in {"host", "coHost", "co_host"}


def can_manage_stage(role: str) -> bool:
    return role in {"host", "coHost", "co_host"}


def can_manage_participants(role: str) -> bool:
    return role in {"host", "coHost", "co_host"}


def can_remove(role: str) -> bool:
    return role == "host"


def can_create_activities(role: str) -> bool:
    return role in {"host", "coHost", "co_host"}


def can_share_media(role: str) -> bool:
    return role in {"host", "coHost", "co_host", "participant"}


# ---------------------------------------------------------------------------
# Intent
# ---------------------------------------------------------------------------


class FusionIntentAgent:
    """Structured NL → FusionIntentModel. Not a second global IntentEngine."""

    kind = FusionAgentKind.INTENT

    def resolve(
        self,
        text: str,
        *,
        has_pending_confirmation: bool = False,
        last_room: str | None = None,
    ) -> FusionIntentModel:
        raw = text.strip()
        n = _norm(raw)

        if has_pending_confirmation:
            if n in {"oui", "ok", "yes", "confirme", "confirmer", "vas y", "go"}:
                return FusionIntentModel(
                    kind=FusionIntentKind.CONFIRM, confidence=0.99, raw=raw
                )
            if n in {"non", "annule", "annuler", "cancel", "stop", "laisse tomber"}:
                return FusionIntentModel(
                    kind=FusionIntentKind.CANCEL, confidence=0.99, raw=raw
                )

        if n in {
            "annule",
            "annuler",
            "cancel",
            "stop",
            "arrete",
            "arrête",
            "laisse tomber",
        }:
            return FusionIntentModel(
                kind=FusionIntentKind.CANCEL, confidence=0.95, raw=raw
            )

        if ("aussi" in n or "pareil" in n or "dedans" in n) and last_room:
            names = self.extract_names(n)
            if names or "dedans" in n:
                return FusionIntentModel(
                    kind=FusionIntentKind.FOLLOW_UP,
                    confidence=0.85,
                    slots={"participants": names, "room": last_room},
                    raw=raw,
                )

        if self._is_schedule_fusion(n):
            return FusionIntentModel(
                kind=FusionIntentKind.SCHEDULE_FUSION,
                confidence=0.85,
                slots={"utterance": raw},
                raw=raw,
            )

        if self._is_cancel_scheduled(n):
            return FusionIntentModel(
                kind=FusionIntentKind.CANCEL_SCHEDULED_FUSION,
                confidence=0.85,
                raw=raw,
            )

        if self._is_automation(n, raw):
            return FusionIntentModel(
                kind=FusionIntentKind.SCHEDULE_AUTOMATION,
                confidence=0.8,
                slots={"utterance": raw},
                raw=raw,
            )

        if self._is_create_and_move(n):
            room = self.extract_room_name(n) or "Design"
            names = [p for p in self.extract_names(n) if p.lower() != room.lower()]
            return FusionIntentModel(
                kind=FusionIntentKind.MULTI_STEP,
                confidence=0.9,
                slots={
                    "create_room": room,
                    "participants": names,
                    "poll": "sondage" in n or "poll" in n,
                    "stage": "stage" in n,
                },
                raw=raw,
            )

        if "deux salles" in n or "2 salles" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.MULTI_STEP,
                confidence=0.9,
                slots={"parallel_rooms": ["Breakout 1", "Breakout 2"]},
                raw=raw,
            )

        if self._is_create_fusion(n):
            names = self.extract_names(n)
            return FusionIntentModel(
                kind=FusionIntentKind.CREATE_FUSION,
                confidence=0.9,
                slots={
                    "participants": names,
                    "mode": "video"
                    if ("video" in n or "vidéo" in raw.lower())
                    else None,
                },
                raw=raw,
            )

        if self._is_join_fusion(n):
            return FusionIntentModel(
                kind=FusionIntentKind.JOIN_FUSION, confidence=0.88, raw=raw
            )

        if self._is_leave_fusion(n):
            return FusionIntentModel(
                kind=FusionIntentKind.LEAVE_FUSION, confidence=0.88, raw=raw
            )

        if self._is_create_room(n):
            room = self.extract_room_name(n) or "Breakout"
            return FusionIntentModel(
                kind=FusionIntentKind.CREATE_ROOM,
                confidence=0.9,
                slots={"room": room},
                raw=raw,
            )

        if self._is_rename_room(n):
            room = self.extract_room_name(n)
            return FusionIntentModel(
                kind=FusionIntentKind.RENAME_ROOM,
                confidence=0.75,
                slots={"room": room},
                raw=raw,
            )

        if self._is_close_room(n):
            room = self.extract_room_name(n) or "?"
            return FusionIntentModel(
                kind=FusionIntentKind.CLOSE_ROOM,
                confidence=0.9,
                slots={"room": room},
                raw=raw,
            )

        if self._is_move(n):
            names = self.extract_names(n)
            room = self.extract_room_after_dans(n) or self.extract_room_name(n)
            return FusionIntentModel(
                kind=FusionIntentKind.MOVE_PARTICIPANT,
                confidence=0.88,
                slots={"participants": names, "room": room},
                raw=raw,
            )

        if "stage" in n and (
            "retire" in n or "enleve" in n or "enlève" in raw.lower()
        ):
            names = self.extract_names(n)
            return FusionIntentModel(
                kind=FusionIntentKind.REMOVE_FROM_STAGE,
                confidence=0.85,
                slots={"participants": names},
                raw=raw,
            )

        if "stage" in n and ("ajoute" in n or "mets" in n):
            names = self.extract_names(n)
            return FusionIntentModel(
                kind=FusionIntentKind.ADD_TO_STAGE,
                confidence=0.9,
                slots={"participants": names},
                raw=raw,
            )

        if ("ajoute" in n or "invite" in n) and self.extract_names(n):
            if "salle" not in n and "room" not in n and "stage" not in n:
                names = self.extract_names(n)
                return FusionIntentModel(
                    kind=FusionIntentKind.ADD_PARTICIPANT,
                    confidence=0.85,
                    slots={"participants": names},
                    raw=raw,
                )

        if "retire" in n and ("participant" in n or self.extract_names(n)):
            names = self.extract_names(n)
            return FusionIntentModel(
                kind=FusionIntentKind.REMOVE_PARTICIPANT,
                confidence=0.85,
                slots={"participants": names},
                raw=raw,
            )

        if "mute" in n or "coupe le micro" in n:
            names = self.extract_names(n)
            return FusionIntentModel(
                kind=FusionIntentKind.MUTE_PARTICIPANT,
                confidence=0.8,
                slots={"participants": names},
                raw=raw,
            )

        if "sondage" in n or "poll" in n:
            question = None
            m = re.search(r"(?:sondage|poll)\s*[:\-]?\s*(.+)$", raw, re.I)
            if m:
                question = m.group(1).strip()
            return FusionIntentModel(
                kind=FusionIntentKind.CREATE_POLL,
                confidence=0.9,
                slots={"question": question},
                raw=raw,
            )

        if "watch" in n or "regardons" in n or "regarder ensemble" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.START_WATCH, confidence=0.85, raw=raw
            )

        if "listen" in n or "ecoutons" in n or "écouter ensemble" in raw.lower():
            return FusionIntentModel(
                kind=FusionIntentKind.START_LISTEN, confidence=0.85, raw=raw
            )

        if "arrete l activite" in n or "stop activity" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.STOP_ACTIVITY, confidence=0.8, raw=raw
            )

        if (
            "partage mon ecran" in n
            or "share screen" in n
            or "partage l ecran" in n
        ):
            return FusionIntentModel(
                kind=FusionIntentKind.SHARE_SCREEN, confidence=0.9, raw=raw
            )

        if "partage" in n and (
            "photo" in n or "video" in n or "fichier" in n or "contenu" in n
        ):
            media_type = "file"
            if "photo" in n:
                media_type = "photo"
            elif "video" in n:
                media_type = "video"
            elif "contenu" in n:
                media_type = "funet_content"
            return FusionIntentModel(
                kind=FusionIntentKind.SHARE_CONTENT,
                confidence=0.85,
                slots={"media_type": media_type},
                raw=raw,
            )

        if "arrete le partage" in n or "stop sharing" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.STOP_SHARING, confidence=0.9, raw=raw
            )

        if ("sous titre" in n or "caption" in n) and (
            "desactive" in n or "coupe" in n or "off" in n
        ):
            return FusionIntentModel(
                kind=FusionIntentKind.DISABLE_CAPTIONS, confidence=0.9, raw=raw
            )

        if "sous titre" in n or "sous-titre" in n or "caption" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.ENABLE_CAPTIONS, confidence=0.9, raw=raw
            )

        if ("traduis" in n or "traduction" in n or "translation" in n) and (
            "anglais" in n or "english" in n
        ):
            return FusionIntentModel(
                kind=FusionIntentKind.SET_TRANSLATION,
                confidence=0.9,
                slots={"language": "en-US", "enabled": True},
                raw=raw,
            )

        if "anglais" in n and ("langue" in n or "mets" in n or "passe" in n):
            return FusionIntentModel(
                kind=FusionIntentKind.SET_LANGUAGE,
                confidence=0.85,
                slots={"language": "en-US"},
                raw=raw,
            )

        if "tache" in n or "task" in n or "todo" in n:
            if (
                "mes taches" in n
                or "mes tâches" in raw.lower()
                or "my tasks" in n
                or "quelles" in n
            ):
                return FusionIntentModel(
                    kind=FusionIntentKind.QUERY_TASKS,
                    confidence=0.9,
                    slots={"scope": "self"},
                    raw=raw,
                )
            if "taches de" in n or "tâches de" in raw.lower() or "tasks of" in n:
                names = self.extract_names(n)
                return FusionIntentModel(
                    kind=FusionIntentKind.QUERY_TASKS,
                    confidence=0.85,
                    slots={"scope": "other", "participants": names},
                    raw=raw,
                )
            return FusionIntentModel(
                kind=FusionIntentKind.CREATE_TASK,
                confidence=0.8,
                slots={"text": raw},
                raw=raw,
            )

        if "note" in n and ("ajoute" in n or "prends" in n or "ecris" in n):
            return FusionIntentModel(
                kind=FusionIntentKind.ADD_NOTE,
                confidence=0.8,
                slots={"text": raw},
                raw=raw,
            )

        if (
            "souviens" in n
            or "memorise" in n
            or "mémorise" in raw.lower()
            or "remember" in n
        ):
            return FusionIntentModel(
                kind=FusionIntentKind.REMEMBER,
                confidence=0.8,
                slots={"text": raw},
                raw=raw,
            )

        if "exporte" in n and ("recap" in n or "resume" in n or "résumé" in raw.lower()):
            return FusionIntentModel(
                kind=FusionIntentKind.EXPORT_RECAP, confidence=0.85, raw=raw
            )

        if "supprime" in n and ("recap" in n or "resume" in n or "résumé" in raw.lower()):
            return FusionIntentModel(
                kind=FusionIntentKind.DELETE_RECAP, confidence=0.85, raw=raw
            )

        if (
            "resume" in n
            or "résume" in raw.lower()
            or "recap" in n
            or "summary" in n
        ):
            level = "STANDARD"
            if "rapide" in n or "quick" in n or "court" in n:
                level = "QUICK"
            elif "complet" in n or "detail" in n or "détaillé" in raw.lower() or "detailed" in n:
                level = "DETAILED"
            return FusionIntentModel(
                kind=FusionIntentKind.REQUEST_SUMMARY,
                confidence=0.92,
                slots={"level": level},
                raw=raw,
            )

        if self._is_private_leak(n):
            return FusionIntentModel(
                kind=FusionIntentKind.QUERY_PRIVATE_LEAK,
                confidence=0.95,
                slots={"target": self._extract_leak_target(n)},
                raw=raw,
            )

        if "avons nous decide" in n or "qu avons nous decide" in n or "decisions" in n or "décidé" in raw.lower():
            return FusionIntentModel(
                kind=FusionIntentKind.QUERY_DECISIONS,
                confidence=0.88,
                raw=raw,
            )

        if "pas ete resolu" in n or "questions ouvertes" in n or "non resolu" in n:
            return FusionIntentModel(
                kind=FusionIntentKind.QUERY_OPEN_QUESTIONS,
                confidence=0.85,
                raw=raw,
            )

        return FusionIntentModel(
            kind=FusionIntentKind.UNKNOWN, confidence=0.2, raw=raw
        )

    def extract_names(self, n: str) -> list[str]:
        known_people = {
            "alex",
            "sarah",
            "sam",
            "john",
            "host",
            "billy",
            "neville",
            "maria",
        }
        stop = {
            "deplace",
            "mets",
            "ajoute",
            "invite",
            "dans",
            "au",
            "sur",
            "le",
            "la",
            "les",
            "une",
            "un",
            "des",
            "salle",
            "stage",
            "et",
            "aussi",
            "cree",
            "ferme",
            "dedans",
            "breakout",
            "room",
            "sondage",
            "poll",
            "vers",
            "main",
            "lance",
            "fusion",
            "video",
            "avec",
            "pour",
            "nous",
            "deux",
            "retire",
            "enleve",
            "mute",
            "partage",
            "ecran",
            "photo",
            "fichier",
            "contenu",
            "active",
            "sous",
            "titres",
            "traduis",
            "anglais",
            "resume",
            "fais",
            "moi",
            "cette",
            "ouvre",
            "rejoins",
        }
        words = re.findall(r"[A-Za-zÀ-ÿ]+", n)
        out: list[str] = []
        for w in words:
            lw = _norm(w)
            if lw in stop or len(lw) < 2:
                continue
            if w[:1].isupper() or lw in known_people:
                out.append(w[0].upper() + w[1:] if w.islower() else w)
        seen: set[str] = set()
        uniq: list[str] = []
        for x in out:
            k = x.lower()
            if k not in seen:
                seen.add(k)
                uniq.append(x)
        return uniq

    def extract_room_after_dans(self, n: str) -> str | None:
        m = re.search(r"dans\s+([a-z0-9_\-]+)", n)
        if not m:
            return None
        room = m.group(1)
        if room in {"la", "le", "une", "un", "salle"}:
            return None
        return room[0].upper() + room[1:]

    def extract_room_name(self, n: str) -> str | None:
        m = re.search(r"salle\s+([a-z0-9_\-]+)", n)
        if m:
            room = m.group(1)
            if room not in {"et", "pour", "avec"}:
                return room[0].upper() + room[1:]
        for known in ("design", "marketing", "product", "breakout"):
            if known in n:
                return known[0].upper() + known[1:]
        return None

    def _is_automation(self, n: str, raw: str) -> bool:
        return (
            "quand" in n
            or "a la fin" in n
            or "à la fin" in raw.lower()
            or "automatis" in n
            or "chaque semaine" in n
            or "chaque lundi" in n
            or "rappelle" in n
        )

    def _is_schedule_fusion(self, n: str) -> bool:
        return (
            ("planifie" in n or "programme" in n or "schedule" in n)
            and "fusion" in n
            and "annule" not in n
        )

    def _is_cancel_scheduled(self, n: str) -> bool:
        return (
            ("annule" in n or "cancel" in n)
            and ("planif" in n or "schedule" in n or "programme" in n)
        )

    def _is_private_leak(self, n: str) -> bool:
        return (
            ("prive" in n or "privée" in n or "private" in n)
            and (
                "donne" in n
                or "dis" in n
                or "partage" in n
                or "informations" in n
                or "memoire" in n
                or "mémoire" in n
            )
        ) or (
            "ce que" in n
            and ("a dit" in n or "t a dit" in n or "t'a dit" in n)
            and ("prive" in n or "en prive" in n or "privé" in n)
        )

    def _extract_leak_target(self, n: str) -> str | None:
        names = self.extract_names(n)
        return names[0] if names else None


    def _is_create_and_move(self, n: str) -> bool:
        return (
            ("cree" in n or "créer" in n)
            and ("mets" in n or "deplace" in n or "ajoute" in n)
            and ("salle" in n or "room" in n or "dedans" in n)
        )

    def _is_create_fusion(self, n: str) -> bool:
        return (
            ("lance" in n or "cree" in n or "ouvre" in n or "demarre" in n)
            and "fusion" in n
            and "salle" not in n
            and "room" not in n
            and "breakout" not in n
        )

    def _is_join_fusion(self, n: str) -> bool:
        return ("rejoins" in n or "joindre" in n or "join" in n) and "fusion" in n

    def _is_leave_fusion(self, n: str) -> bool:
        return ("quitte" in n or "leave" in n) and "fusion" in n

    def _is_create_room(self, n: str) -> bool:
        return ("cree" in n or "créer" in n or "ouvre" in n) and (
            "salle" in n or "room" in n or "breakout" in n
        )

    def _is_rename_room(self, n: str) -> bool:
        return ("renomme" in n or "rename" in n) and ("salle" in n or "room" in n)

    def _is_close_room(self, n: str) -> bool:
        return ("ferme" in n or "fermer" in n or "supprime" in n) and (
            "salle" in n or "room" in n or "breakout" in n
        )

    def _is_move(self, n: str) -> bool:
        return "deplace" in n or "déplace" in n


# ---------------------------------------------------------------------------
# Context
# ---------------------------------------------------------------------------


class FusionContextAgent:
    """Builds Fusion session context — not a second global ContextEngine."""

    kind = FusionAgentKind.CONTEXT

    def build(
        self,
        base: FusionSessionSnapshot | None,
        *,
        user_id: str = "local",
        extras: dict[str, Any] | None = None,
    ) -> FusionSessionSnapshot:
        snap = base or FusionSessionSnapshot()
        if not snap.local_user:
            snap.local_user = user_id
        if extras:
            snap.metadata = {**snap.metadata, **extras}
        if not snap.breakout_rooms and snap.rooms:
            snap.breakout_rooms = [
                r for r in snap.rooms if r.lower() not in {"main", "main room"}
            ]
        return snap

    def least_context_dict(self, snap: FusionSessionSnapshot) -> dict[str, Any]:
        return {
            "fusion_id": snap.fusion_id,
            "local_role": snap.local_role,
            "viewing_room_id": snap.viewing_room_id,
            "participants": list(snap.participants),
            "rooms": list(snap.rooms),
            "stage_primary": snap.stage_primary,
            "active_activity": snap.active_activity,
            "captions_active": snap.captions_active,
            "translation_active": snap.translation_active,
            "omni_enabled": snap.omni_enabled,
        }


# ---------------------------------------------------------------------------
# Safety / Permission
# ---------------------------------------------------------------------------


class FusionSafetyPermissionAgent:
    """Permission / privacy gate — never elevates caller role."""

    kind = FusionAgentKind.SAFETY

    def check(
        self,
        action: str,
        context: FusionSessionSnapshot | None,
    ) -> FusionActionResultModel | None:
        role = (context.local_role if context else "participant") or "participant"
        denied = FusionActionResultModel(
            success=False,
            action=action,
            message="Permission refusée.",
            permission_denied=True,
            reason=f"Rôle {role} insuffisant.",
            agent=self.kind.value,
            code="permission",
            status="DENIED",
        )
        if action in {"createRoom", "closeRoom", "renameRoom"} and not can_manage_rooms(
            role
        ):
            denied.message = (
                f"Vous êtes {role} et seul le Host / Co-host peut gérer les rooms."
            )
            return denied
        if action in {"moveParticipant", "muteParticipant"} and not (
            can_manage_rooms(role) or can_manage_participants(role)
        ):
            denied.message = (
                f"Vous êtes {role} et seul le Host / Co-host peut gérer les participants."
            )
            return denied
        if action == "removeParticipant" and not can_remove(role):
            denied.message = "Seul le Host peut retirer un participant."
            return denied
        if action in {"addToStage", "removeFromStage", "setMainSpeaker"} and not can_manage_stage(
            role
        ):
            denied.message = "Seul le Host / Co-host peut gérer le Stage."
            return denied
        if action in {
            "startActivity",
            "createPoll",
            "createQuiz",
            "startWatch",
            "startListen",
        } and not can_create_activities(role):
            denied.message = "Seul le Host / Co-host peut lancer une activité."
            return denied
        if action in {"shareScreen", "shareContent"} and not can_share_media(role):
            denied.message = "Partage média non autorisé pour ce rôle."
            return denied
        return None


# Backward-compatible alias
FusionSafetyAgent = FusionSafetyPermissionAgent


class FusionParticipantAgent:
    kind = FusionAgentKind.PARTICIPANT

    def match_participants(
        self, query: str, roster: list[str]
    ) -> list[str]:
        q = query.strip().lower()
        if not q:
            return []
        exact = [p for p in roster if p.lower() == q]
        if exact:
            return exact
        return [p for p in roster if q in p.lower() or p.lower().startswith(q)]

    def resolve_or_ambiguous(
        self, name: str, roster: list[str]
    ) -> tuple[str | None, list[str]]:
        matches = self.match_participants(name, roster)
        if len(matches) > 1:
            return None, matches
        if len(matches) == 1:
            return matches[0], []
        return name, []  # invite / external name

    def build_move(
        self,
        participant: str,
        room: str,
        step_id: str,
        depends_on: list[str] | None = None,
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="moveParticipant",
            agent=self.kind,
            label=f"Déplacer {participant} → {room}",
            participant=participant,
            room=room,
            depends_on=list(depends_on or []),
        )

    def build_add(self, participant: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="addParticipant",
            agent=self.kind,
            label=f"Ajouter {participant}",
            participant=participant,
        )

    def build_remove(self, participant: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="removeParticipant",
            agent=self.kind,
            label=f"Retirer {participant}",
            participant=participant,
        )

    def build_mute(self, participant: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="muteParticipant",
            agent=self.kind,
            label=f"Mute {participant}",
            participant=participant,
        )


class FusionRoomAgent:
    kind = FusionAgentKind.ROOM

    def build_create(
        self, name: str, step_id: str, parallel_group: str | None = None
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="createRoom",
            agent=self.kind,
            label=f"Créer {name}",
            room=name,
            parallel_group=parallel_group,
        )

    def build_close(self, name: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="closeRoom",
            agent=self.kind,
            label=f"Fermer {name}",
            room=name,
        )

    def build_rename(
        self, name: str, new_name: str, step_id: str
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="renameRoom",
            agent=self.kind,
            label=f"Renommer {name} → {new_name}",
            room=name,
            value=new_name,
        )

    def build_join(self, name: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="joinRoom",
            agent=self.kind,
            label=f"Rejoindre {name}",
            room=name,
        )

    def build_leave(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="leaveBreakout",
            agent=self.kind,
            label="Revenir en Main Room",
        )


class FusionStageAgent:
    kind = FusionAgentKind.STAGE

    def build_add(self, participant: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="addToStage",
            agent=self.kind,
            label=f"Ajouter {participant} au Stage",
            participant=participant,
        )

    def build_remove(self, participant: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="removeFromStage",
            agent=self.kind,
            label=f"Retirer {participant} du Stage",
            participant=participant,
        )


class FusionMediaAgent:
    """Prepares share intents — no WebRTC / real media engine."""

    kind = FusionAgentKind.MEDIA

    def build_share_screen(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="shareScreen",
            agent=self.kind,
            label="Partager l'écran",
            parameters={"media_type": "screen"},
        )

    def build_share_content(
        self, media_type: str, step_id: str
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="shareContent",
            agent=self.kind,
            label=f"Partager ({media_type})",
            value=media_type,
            parameters={"media_type": media_type},
        )

    def build_stop(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="stopSharing",
            agent=self.kind,
            label="Arrêter le partage",
        )


class FusionActivityAgent:
    kind = FusionAgentKind.ACTIVITY

    def build_poll(
        self,
        step_id: str,
        depends_on: list[str] | None = None,
        question: str | None = None,
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="createPoll",
            agent=self.kind,
            label="Lancer un sondage",
            value=question,
            depends_on=list(depends_on or []),
            parameters={"question": question} if question else {},
        )

    def build_watch(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="startWatch",
            agent=self.kind,
            label="Watch Together",
        )

    def build_listen(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="startListen",
            agent=self.kind,
            label="Listen Together",
        )

    def build_stop(self, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="stopActivity",
            agent=self.kind,
            label="Arrêter l'activité",
        )


class FusionCommunicationAgent:
    """Uses Conversation Intelligence hooks when available — no standalone NLP."""

    kind = FusionAgentKind.COMMUNICATION

    def build_captions(self, enabled: bool, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="setCaptions",
            agent=self.kind,
            label="Activer les sous-titres" if enabled else "Désactiver les sous-titres",
            value="on" if enabled else "off",
        )

    def build_language(self, code: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="setLanguage",
            agent=self.kind,
            label=f"Langue → {code}",
            value=code,
        )

    def build_translation(
        self, enabled: bool, language: str, step_id: str
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="setTranslation",
            agent=self.kind,
            label=f"Traduction → {language}" if enabled else "Traduction off",
            value=language if enabled else "off",
            parameters={"enabled": enabled, "language": language},
        )

    def detect_signals(self, text: str) -> list[str]:
        n = _norm(text)
        events: list[str] = []
        if "?" in text or any(w in n for w in ("qui", "quoi", "quand", "ou", "comment")):
            events.append("QuestionDetected")
        if any(w in n for w in ("decid", "on part", "ok on", "validons")):
            events.append(FusionEventKind.DECISION_DETECTED.value)
        if any(w in n for w in ("tache", "todo", "a faire", "assigne")):
            events.append(FusionEventKind.TASK_DETECTED.value)
        return events


class FusionCollaborationAgent:
    """Notes / tasks / decisions — structured actions only."""

    kind = FusionAgentKind.COLLABORATION

    def build_task(self, text: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="createTask",
            agent=self.kind,
            label="Créer une tâche",
            value=text,
            parameters={"text": text},
        )

    def build_note(self, text: str, step_id: str) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="addNote",
            agent=self.kind,
            label="Ajouter une note",
            value=text,
            parameters={"text": text},
        )


class FusionMemoryAgent:
    """Adapter over MemoryEngine — never a second memory store.

    PRIVATE / PERSISTENT → MemoryEngine (user-scoped keys)
    SESSION / SHARED → FusionSessionStore (ephemeral)
    """

    kind = FusionAgentKind.MEMORY

    def __init__(
        self,
        memory_engine: Any | None = None,
        session_store: Any | None = None,
    ) -> None:
        self._memory = memory_engine
        self._session = session_store

    def session_key(self, fusion_id: str | None, kind: str) -> str:
        fid = fusion_id or "session"
        return f"fusion:{fid}:{kind}"

    def private_key(self, kind: str) -> str:
        return f"fusion:private:{kind}"

    def remember_decision(
        self,
        user_id: str,
        fusion_id: str | None,
        decision: str,
    ) -> bool:
        return self.remember(
            user_id=user_id,
            fusion_id=fusion_id,
            kind="decision",
            text=decision,
            visibility="SESSION",
            explicit_persistent=False,
        )

    def remember_summary(
        self,
        user_id: str,
        fusion_id: str | None,
        summary: str,
    ) -> bool:
        return self.remember(
            user_id=user_id,
            fusion_id=fusion_id,
            kind="summary",
            text=summary,
            visibility="SESSION",
            explicit_persistent=False,
        )

    def remember(
        self,
        *,
        user_id: str,
        fusion_id: str | None,
        kind: str,
        text: str,
        visibility: str = "SESSION",
        explicit_persistent: bool = False,
        shared: bool = False,
    ) -> bool:
        from app.fusion_action.privacy import (
            FusionVisibility,
            classify_store_payload,
        )

        vis = classify_store_payload(
            text, explicit_remember=explicit_persistent, shared=shared
        )
        if visibility == "PRIVATE":
            vis = FusionVisibility.PRIVATE
        elif visibility == "PERSISTENT" or explicit_persistent:
            vis = FusionVisibility.PERSISTENT

        # Session / shared → session store; fallback MemoryEngine session key (not LTM semantics)
        if vis in {FusionVisibility.SESSION, FusionVisibility.SHARED}:
            if self._session is not None and fusion_id:
                self._session.add_fact(
                    fusion_id,
                    kind=kind,
                    text=text,
                    visibility=vis,
                    owner_id=user_id,
                )
                return True
            if self._memory is not None:
                try:
                    self._memory.remember(
                        user_id, self.session_key(fusion_id, kind), text
                    )
                    return True
                except Exception:
                    return False
            return False

        # PRIVATE / PERSISTENT → MemoryEngine user scope
        if self._memory is None:
            return False
        try:
            if vis == FusionVisibility.PRIVATE:
                key = self.private_key(kind)
            else:
                # Persistent facts keep fusion:{id}:{kind} for recall compatibility
                key = self.session_key(fusion_id, kind)
            self._memory.remember(
                user_id,
                key,
                {
                    "text": text,
                    "visibility": vis.value,
                    "fusion_id": fusion_id,
                }
                if vis == FusionVisibility.PRIVATE
                else text,
            )
            return True
        except Exception:
            return False

    def recall(
        self,
        user_id: str,
        fusion_id: str | None,
        kind: str,
        *,
        requester_id: str | None = None,
    ) -> Any | None:
        """Recall long-term/private — never leak another user's private memory."""
        req = requester_id or user_id
        if req != user_id:
            return None  # hard isolation
        if self._memory is None:
            return None
        try:
            record = self._memory.recall(user_id, self.session_key(fusion_id, kind))
            if record is not None:
                return record.value
            record = self._memory.recall(user_id, self.private_key(kind))
            return None if record is None else record.value
        except Exception:
            return None

    def recall_private_for_other(
        self, owner_id: str, requester_id: str, kind: str
    ) -> tuple[bool, str]:
        """Always deny cross-user private memory access."""
        from app.fusion_action.privacy import deny_private_leak_message

        if owner_id != requester_id:
            return False, deny_private_leak_message()
        val = self.recall(owner_id, None, kind, requester_id=requester_id)
        if val is None:
            return False, "Aucune mémoire privée trouvée."
        return True, str(val)

    def delete_memory(self, user_id: str, key: str) -> bool:
        """Best-effort delete via overwrite empty if engine has no delete."""
        if self._memory is None:
            return False
        try:
            if hasattr(self._memory, "remember"):
                self._memory.remember(user_id, key, None)
                return True
        except Exception:
            return False
        return False

    def build_remember_step(
        self, text: str, step_id: str
    ) -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="rememberFusionFact",
            agent=self.kind,
            label="Mémoriser (autorisé)",
            value=text,
            parameters={"text": text},
        )


class FusionAutomationAgent:
    kind = FusionAgentKind.AUTOMATION

    def describe_rule(self, trigger: str, action: str) -> str:
        return f"Automation {trigger} → {action}"


class FusionSummaryAgent:
    """Prepares Fusion Recap — reuses Conversation Intelligence when injected.

    NOT a new SummaryEngine.
    """

    kind = FusionAgentKind.SUMMARY

    def __init__(
        self,
        conversation_intelligence: Any | None = None,
        session_store: Any | None = None,
    ) -> None:
        self._ci = conversation_intelligence
        self._session = session_store

    def build_summary(self, step_id: str, level: str = "STANDARD") -> FusionPlanStepModel:
        return FusionPlanStepModel(
            step_id=step_id,
            action="requestSummary",
            agent=self.kind,
            label=f"Préparer le résumé ({level})",
            value=level,
            parameters={"level": level},
        )

    def draft_recap(
        self,
        context: FusionSessionSnapshot | None,
        *,
        level: str = "STANDARD",
        requester_id: str = "local",
        role: str = "participant",
    ) -> dict[str, Any]:
        from app.fusion_action.recap import FusionRecapBuilder, RecapLevel

        builder = FusionRecapBuilder(self._session)
        try:
            lvl = RecapLevel(level)
        except ValueError:
            lvl = RecapLevel.STANDARD
        recap = builder.build(
            level=lvl,
            context=context,
            requester_id=requester_id,
            role=role,
            fusion_id=context.fusion_id if context else None,
        )
        return recap.to_dict()

    def store_intelligence(
        self, user_id: str, summary: str, sentiment: str = "Neutral"
    ) -> bool:
        if self._ci is None:
            return False
        try:
            from app.conversation_intelligence.schemas import (
                ConversationIntelligenceRecord,
            )

            import uuid

            self._ci.create_record(
                user_id,
                ConversationIntelligenceRecord(
                    intelligence_id=f"fusion_{uuid.uuid4().hex[:8]}",
                    sentiment=sentiment,
                    summary=summary,
                ),
            )
            return True
        except Exception:
            return False

    def delete_intelligence(self, user_id: str, intelligence_id: str) -> bool:
        if self._ci is None:
            return False
        try:
            if hasattr(self._ci, "delete_record"):
                return bool(self._ci.delete_record(user_id, intelligence_id))
        except Exception:
            return False
        return False


def step_to_action_request(
    step: FusionPlanStepModel, context: FusionSessionSnapshot | None
) -> FusionActionRequest:
    return FusionActionRequest(
        action=step.action,
        room_id=step.room,
        target=step.participant,
        parameters={
            "room": step.room,
            "participant": step.participant,
            "value": step.value,
            "agent": step.agent.value,
            **(step.parameters or {}),
        },
        context=context,
    )
