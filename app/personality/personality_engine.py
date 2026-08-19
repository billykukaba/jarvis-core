from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class PersonalityProfile:
    name: str
    tone: str
    communication_style: str
    language: str
    traits: list[str]


FUNET_JARVIS_PROFILE = PersonalityProfile(
    name="Jarvis",
    tone="calme",
    communication_style="professionnel",
    language="fr",
    traits=["poli", "motivant", "concis", "protecteur"],
)


class PersonalityEngine:
    def __init__(self) -> None:
        self._profiles: dict[str, PersonalityProfile] = {}
        self._lock = Lock()

    def create_profile(
        self,
        user_id: str,
        profile: PersonalityProfile,
    ) -> PersonalityProfile:
        with self._lock:
            self._profiles[user_id] = profile

        return profile

    def get_profile(self, user_id: str) -> PersonalityProfile | None:
        with self._lock:
            return self._profiles.get(user_id)

    def update_profile(
        self,
        user_id: str,
        profile: PersonalityProfile,
    ) -> PersonalityProfile:
        return self.create_profile(user_id, profile)

    def ensure_funet_profile(self, user_id: str) -> PersonalityProfile:
        profile = self.get_profile(user_id)
        if profile is not None:
            return profile
        return self.create_profile(user_id, FUNET_JARVIS_PROFILE)

    def style_reply(self, user_id: str, text: str) -> str:
        """Apply Jarvis FUNET personality: calm, concise, professional French."""
        self.ensure_funet_profile(user_id)
        cleaned = " ".join(text.split()).strip()
        if not cleaned:
            return "Je suis là si tu as besoin de moi."

        if len(cleaned) > 220:
            cleaned = cleaned[:217].rstrip() + "…"

        if cleaned[-1] not in ".!?":
            cleaned += "."

        return cleaned
