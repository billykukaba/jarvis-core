from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from typing import Any


_FACADE = "personality.facade"


@dataclass(frozen=True)
class PersonalityProfile:
    name: str
    tone: str
    communication_style: str
    language: str
    traits: list[str]


class PersonalityEngine:
    """Facade over the same communication records the cognitive cycle reads."""

    def __init__(self, port: Any | None = None) -> None:
        self._port = port
        self._lock = Lock()

    def attach_port(self, port: Any) -> None:
        with self._lock:
            self._port = port

    def create_profile(
        self,
        user_id: str,
        profile: PersonalityProfile,
    ) -> PersonalityProfile:
        with self._lock:
            return self._store(user_id, profile)

    def get_profile(self, user_id: str) -> PersonalityProfile | None:
        with self._lock:
            return self._read(user_id)

    def update_profile(
        self,
        user_id: str,
        profile: PersonalityProfile,
    ) -> PersonalityProfile:
        return self.create_profile(user_id, profile)

    def _genome(self) -> Any:
        from app.cognitive_super_core.memory_hub import central_genome
        from app.cognitive_super_core.memory_layer import MemoryGenome

        if self._port is None:
            return central_genome()
        return MemoryGenome(self._port)

    def _store(self, user_id: str, profile: PersonalityProfile) -> PersonalityProfile:
        from app.cognitive_super_core.continuity import communication, save_communication
        from app.personality.catalog import list_profiles, profile_by_name

        genome = self._genome()
        port = self._port if self._port is not None else genome._port
        if profile_by_name(profile.name) is None:
            current = self._read(user_id)
            if current is not None:
                return current
            default = list_profiles()[0]["name"]
            return PersonalityProfile(
                name=default,
                tone=profile.tone,
                communication_style="vous",
                language=profile.language or "fr",
                traits=[],
            )
        address = profile.communication_style if profile.communication_style in {"tu", "vous"} else ""
        save_communication(
            genome,
            user_id,
            profile=profile.name,
            address=address,
            language=profile.language,
        )
        port.remember(
            user_id,
            _FACADE,
            {
                "tone": profile.tone,
                "traits": list(profile.traits),
                "communication_style": profile.communication_style,
            },
        )
        stored = communication(_CommunicationView(genome), user_id)
        style = stored["address"] if profile.communication_style in {"tu", "vous"} else profile.communication_style
        return PersonalityProfile(
            name=stored["profile"],
            tone=profile.tone,
            communication_style=style,
            language=stored["language"],
            traits=list(profile.traits),
        )

    def _read(self, user_id: str) -> PersonalityProfile | None:
        from app.cognitive_super_core.continuity import _ADDRESS, _LANGUAGE, _PROFILE, communication
        from app.cognitive_super_core.contracts import MemoryStatus

        genome = self._genome()
        port = self._port if self._port is not None else genome._port
        facade = port.recall(user_id, _FACADE)
        confirmed = [
            entry
            for entry in genome.list_entries(user_id)
            if entry.predicate in {_PROFILE, _ADDRESS, _LANGUAGE}
            and entry.status == MemoryStatus.CONFIRMED.value
        ]
        if not confirmed and not isinstance(facade, dict):
            return None
        stored = communication(_CommunicationView(genome), user_id)
        tone = str(facade.get("tone") or "") if isinstance(facade, dict) else ""
        traits = facade.get("traits") if isinstance(facade, dict) else []
        style = stored["address"]
        if isinstance(facade, dict) and facade.get("communication_style") not in {"tu", "vous", None, ""}:
            style = str(facade.get("communication_style"))
        return PersonalityProfile(
            name=stored["profile"],
            tone=tone,
            communication_style=style,
            language=stored["language"],
            traits=[item for item in traits if isinstance(item, str)] if isinstance(traits, list) else [],
        )


class _CommunicationView:
    def __init__(self, genome: Any) -> None:
        self.genome = genome
