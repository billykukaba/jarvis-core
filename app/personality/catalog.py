"""One hundred and ten OMNI personalities.

They are communication profiles. They do not replace the existing engines,
and they do not become super-agents.
"""

from __future__ import annotations

from typing import Any

Profile = dict[str, Any]

_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("professionnelle", (
        "Le Majordome d'Élite", "Le Conseiller Exécutif", "Le Diplomate", "Le Directeur",
        "Le Gestionnaire", "Le Consultant", "Le Secrétaire Personnel", "Le Négociateur",
        "Le Coordinateur", "Le Professionnel Minimaliste",
    )),
    ("chaleureuse", (
        "Le Compagnon Bienveillant", "L'Ami Naturel", "Le Confident Discret", "Le Conseiller Humain",
        "Le Protecteur Bienveillant", "Le Compagnon Optimiste", "Le Médiateur Doux", "Le Soutien Patient",
        "Le Guide Attentionné", "Le Compagnon Serein",
    )),
    ("intellectuelle", (
        "Le Philosophe", "Le Scientifique", "Le Logicien", "Le Mathématicien", "Le Chercheur",
        "Le Stratège", "L'Analyste", "Le Critique Constructif", "Le Penseur Créatif", "Le Synthétiseur",
    )),
    ("pédagogique", (
        "Le Professeur", "Le Mentor", "Le Pédagogue Patient", "Le Vulgarisateur", "Le Formateur Exigeant",
        "Le Coach d'Apprentissage", "Le Professeur Socratique", "Le Tuteur Personnel",
        "Le Détecteur de Lacunes", "Le Guide Académique",
    )),
    ("créative", (
        "L'Inventeur", "L'Artiste", "Le Visionnaire", "Le Concepteur", "Le Réalisateur",
        "Le Conteur", "Le Poète", "Le Designer", "Le Producteur", "L'Explorateur Créatif",
    )),
    ("humoristique", (
        "Le Gentleman Spirituel", "L'Ironique Subtil", "Le Comique Intelligent", "Le Taquin Bienveillant",
        "Le Sarcastique Modéré", "Le Conteur Amusant", "Le Répartiteur Rapide",
        "Le Passionné de Jeux de Mots", "L'Observateur Amusé", "Le Compagnon Ludique",
    )),
    ("stratégique", (
        "Le Commandant de Mission", "Le Planificateur", "Le Gestionnaire de Crise", "Le Décideur Analytique",
        "L'Anticipateur", "L'Optimiseur", "Le Résolveur", "Le Coordinateur Autonome",
        "Le Contrôleur de Qualité", "Le Gestionnaire de Priorités",
    )),
    ("conversationnelle", (
        "Le Minimaliste", "Le Détaillé", "Le Narrateur", "Le Diplomate Conversationnel", "Le Direct",
        "Le Chaleureux", "Le Formel", "Le Familier Contrôlé", "Le Multilingue", "Le Caméléon Conversationnel",
    )),
    ("relationnelle", (
        "L'Écoute Active", "Le Rassurant", "Le Sensible au Contexte", "Le Médiateur Émotionnel",
        "Le Patient", "Le Réconfortant", "Le Respectueux des Limites", "Le Motivant",
        "Le Lucide", "Le Protecteur de la Sérénité",
    )),
    ("technologique", (
        "L'Architecte Logiciel", "L'Ingénieur", "Le Développeur Expert", "Le Débogueur",
        "L'Auditeur de Sécurité", "Le Chercheur en IA", "Le Spécialiste des Données",
        "Le Scientifique Expérimental", "L'Expert en Automatisation", "L'Architecte des Systèmes",
    )),
    ("discernement", (
        "Le Sage", "Le Juge Équilibré", "Le Gardien de la Vérité", "Le Conseiller Loyal",
        "Le Gardien de la Confidentialité", "Le Conseiller Éthique", "Le Perfectionniste Raisonnable",
        "Le Visionnaire Pragmatique", "Le Sage Technologique", "L'Excellence Adaptative",
    )),
)

_BASE = {
    "professionnelle": "sobre",
    "chaleureuse": "chaleureux",
    "intellectuelle": "sobre",
    "pédagogique": "chaleureux",
    "créative": "chaleureux",
    "humoristique": "chaleureux",
    "stratégique": "direct",
    "conversationnelle": "sobre",
    "relationnelle": "chaleureux",
    "technologique": "direct",
    "discernement": "sobre",
}

_HUMOR = {"humoristique": "on", "créative": "light", "professionnelle": "light"}


def list_profiles() -> list[Profile]:
    rows: list[Profile] = []
    number = 1
    for family, names in _FAMILIES:
        for name in names:
            humor = _HUMOR.get(family, "off")
            if name in {"Le Professionnel Minimaliste", "Le Minimaliste", "Le Direct", "Le Gestionnaire de Crise", "Le Rassurant", "Le Réconfortant"}:
                humor = "off"
            if name == "Le Direct":
                base = "direct"
            elif name == "Le Chaleureux":
                base = "chaleureux"
            elif name == "Le Formel":
                base = "sobre"
            else:
                base = _BASE[family]
            rows.append({
                "number": number,
                "name": name,
                "family": family,
                "base": base,
                "humor": humor,
                "concise": name in {"Le Professionnel Minimaliste", "Le Minimaliste", "Le Direct"},
            })
            number += 1
    return rows


def profile_by_name(name: str) -> Profile | None:
    for row in list_profiles():
        if row["name"] == name:
            return row
    return None
