"""FUNET domain knowledge graph — lightweight relations (Étape 22).

Not a second heavy KG engine — structured concepts + edges for semantic use.
Authoritative actions remain hosts/funet/feature_catalog.
"""

from __future__ import annotations

from typing import Any

# Concepts (id → metadata)
FUNET_CONCEPTS: dict[str, dict[str, Any]] = {
    "home": {
        "label": "Home",
        "action": "OPEN_HOME",
        "aliases": ["accueil", "page principale", "feed"],
    },
    "flow": {
        "label": "Flow",
        "action": "OPEN_FLOW",
        "aliases": ["videos", "reels", "clips", "shorts", "futext"],
    },
    "chat": {
        "label": "Chat",
        "action": "OPEN_CHAT",
        "aliases": [
            "messages",
            "conversations",
            "discussions",
            "messagerie",
            "dm",
            "inbox",
        ],
    },
    "fusion": {
        "label": "Fusion",
        "action": "OPEN_FUSION",
        "aliases": ["reunion", "conference", "appel"],
    },
    "moi": {
        "label": "Moi",
        "action": "OPEN_ME",
        "aliases": ["profil", "compte", "mon profil"],
    },
    "discover": {
        "label": "Découvrir",
        "action": "OPEN_DISCOVER",
        "aliases": ["tendance", "explorer", "discovert", "nouveautes"],
    },
    "publish": {
        "label": "Publication",
        "action": "CREATE_POST",
        "aliases": ["publier", "post", "contenu"],
    },
    "favorite": {
        "label": "Favorite",
        "action": None,
        "aliases": ["favoris", "gardees", "vidéos gardees", "videos que j ai gardees", "aime"],
    },
    "live": {
        "label": "Live",
        "action": "OPEN_FUSION",
        "aliases": ["direct", "en direct", "livestream"],
        "senses": ["live_en_cours", "live_passe", "fonction_live", "fusion_diffusee"],
    },
    "user": {"label": "Utilisateur", "action": "SEARCH_USER", "aliases": ["personne", "profil"]},
    "message": {"label": "Message", "action": "OPEN_CHAT", "aliases": ["msg", "texto"]},
    "notification": {
        "label": "Notifications",
        "action": "OPEN_NOTIFICATIONS",
        "aliases": ["alertes", "cloche"],
    },
    "settings": {
        "label": "Paramètres",
        "action": "OPEN_SETTINGS",
        "aliases": ["reglages", "configuration"],
    },
    "subscription": {
        "label": "Abonnement",
        "action": None,
        "aliases": ["follow", "suivre", "abonnes"],
    },
    "interaction": {
        "label": "Interaction",
        "action": None,
        "aliases": ["like", "commentaire", "partage"],
    },
}

# Directed relations: (source, relation, target)
FUNET_RELATIONS: tuple[tuple[str, str, str], ...] = (
    ("user", "owns", "moi"),
    ("user", "publishes", "publish"),
    ("user", "favorites", "favorite"),
    ("user", "follows", "subscription"),
    ("user", "joins", "fusion"),
    ("publish", "belongs_to", "user"),
    ("chat", "contains", "message"),
    ("user", "uses", "chat"),
    ("fusion", "has", "live"),
    ("fusion", "has_participants", "user"),
    ("user", "interacts", "interaction"),
    ("favorite", "related_to", "flow"),
    ("favorite", "related_to", "publish"),
    ("moi", "shows", "publish"),
    ("discover", "shows", "publish"),
    ("home", "shows", "publish"),
)


class FunetDomainGraph:
    def concepts(self) -> list[dict[str, Any]]:
        return [
            {"id": cid, **meta} for cid, meta in FUNET_CONCEPTS.items()
        ]

    def relations(self, concept_id: str | None = None) -> list[dict[str, Any]]:
        out = []
        for s, rel, t in FUNET_RELATIONS:
            if concept_id and concept_id not in (s, t):
                continue
            out.append({"source": s, "relation": rel, "target": t})
        return out

    def resolve_concept(self, text: str) -> list[dict[str, Any]]:
        n = " ".join((text or "").lower().split())
        hits: list[dict[str, Any]] = []
        for cid, meta in FUNET_CONCEPTS.items():
            score = 0.0
            if cid in n or meta["label"].lower() in n:
                score = 0.9
            else:
                for a in meta.get("aliases") or []:
                    if a.lower() in n:
                        score = max(score, 0.75)
            if score > 0:
                hits.append(
                    {
                        "conceptId": cid,
                        "label": meta["label"],
                        "action": meta.get("action"),
                        "score": score,
                        "senses": meta.get("senses"),
                    }
                )
        hits.sort(key=lambda x: x["score"], reverse=True)
        return hits
