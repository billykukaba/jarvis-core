"""FUNET feature catalogue — authoritative knowledge for voice commands.

JARVIS Core knows FUNET by design. Host apps only execute returned actions.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FunetFeature:
    """One FUNET capability Jarvis can invoke by voice."""

    action: str
    name: str
    synonyms: tuple[str, ...]
    confirm_message: str
    needs_param: str | None = None  # e.g. "text", "query"
    param_prompt: str = ""
    patterns: tuple[str, ...] = field(default_factory=tuple)


# Priority features for Étape 3 reliability.
FUNET_FEATURES: tuple[FunetFeature, ...] = (
    FunetFeature(
        action="OPEN_HOME",
        name="Home",
        synonyms=(
            "home",
            "accueil",
            "page principale",
            "page d accueil",
            "ecran d accueil",
            "feed principal",
            "fil d actualite",
            "debut",
        ),
        confirm_message="J'ouvre Home.",
        patterns=(
            r"\b(?:ouvre|ouvrir|ouvre[rz]?|va|aller|vas|retourne|retourner|montre|montrer|affiche|afficher|lance|lancer)\b.*\b(?:home|accueil|page\s+principale)\b",
            r"\b(?:va|vas|aller)\s+sur\s+(?:l\s+)?accueil\b",
            r"\b(?:retourne|retourner|reviens|revenir)\b.*\b(?:home|accueil|debut)\b",
            r"\b(?:page\s+principale|page\s+d\s+accueil|ecran\s+d\s+accueil)\b",
            r"\baccueil\b",
            r"^home$",
        ),
    ),
    FunetFeature(
        action="OPEN_CHAT",
        name="Chat",
        synonyms=(
            "chat",
            "messages",
            "messagerie",
            "conversations",
            "discussion",
            "discussions",
            "dm",
            "inbox",
            "boite de reception",
        ),
        confirm_message="J'ouvre Chat.",
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas|montre|montrer|affiche|afficher|lance|lancer)\b.*\b(?:chat|messages?|messagerie|conversations?|discussions?|inbox|dm)\b",
            r"\b(?:je\s+veux|j\s+aimerais|je\s+voudrais)\b.*\b(?:envoyer|ecrire|lire|repondre)\b.*\b(?:message|messages|quelqu)\b",
            r"\b(?:je\s+veux\s+repondre|repondre\s+a\s+quelqu)\b",
            r"\b(?:mes\s+messages|mes\s+conversations|ma\s+messagerie|mes\s+discussions|mes\s+msg)\b",
            r"\b(?:envoy(?:er)?|envoie)\s+(?:moi\s+)?(?:mes\s+)?(?:messages?|msg)\b",
            r"\bva\s+(?:voir|dans)\s+(?:le\s+)?(?:chat|mes\s+discussions)\b",
            r"^discussion$",
            r"^messages$",
            r"^messagerie$",
            r"^chat$",
            r"^conversations?$",
        ),
    ),
    FunetFeature(
        action="OPEN_FLOW",
        name="Flow",
        synonyms=(
            "flow",
            "videos",
            "videos courtes",
            "reels",
            "clips",
            "fil video",
            "shorts",
        ),
        confirm_message="J'ouvre Flow.",
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas|montre|montrer|affiche|afficher|lance|lancer)\b.*\b(?:flow|videos?|reels?|clips?|shorts?)\b",
            r"\b(?:lance|lancer)\s+(?:une\s+)?video\b",
            r"\b(?:je\s+veux\s+regarder|regarder\s+(?:une\s+)?video)\b",
            r"\bmes\s+videos?\b",
            r"\bvideos?\s+courtes\b",
            r"^videos?$",
            r"^flow$",
        ),
    ),
    FunetFeature(
        action="OPEN_DISCOVER",
        name="Découvrir",
        synonyms=(
            "decouvrir",
            "discover",
            "tendance",
            "tendances",
            "explorer",
            "explore",
            "nouveautes",
            "nouveaute",
            "actualites",
        ),
        confirm_message="J'ouvre Découvrir.",
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas|montre|montrer|affiche|afficher|lance|lancer)\b.*\b(?:decouvrir|discover|tendance|tendances|explorer|explore|nouveautes?)\b",
            r"\b(?:je\s+veux\s+voir|voir)\s+les?\s+nouveautes?\b",
            r"\bles?\s+nouveautes?\b",
            r"^decouvrir$",
            r"^tendance$",
            r"^nouveautes?$",
        ),
    ),
    FunetFeature(
        action="OPEN_FUSION",
        name="Fusion",
        synonyms=("fusion", "appel fusion", "conference", "reunion"),
        confirm_message="J'ouvre Fusion.",
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas|montre|montrer|affiche|afficher|lance|lancer)\b.*\b(?:fusion|conference)\b",
            r"^fusion$",
        ),
    ),
    FunetFeature(
        action="OPEN_ME",
        name="Moi",
        synonyms=(
            "profil",
            "mon profil",
            "compte",
            "mon compte",
            "page profil",
            "page moi",
        ),
        confirm_message="J'ouvre votre profil.",
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas|affiche|afficher)\b.*\b(?:moi|profil|compte)\b",
            r"\b(?:montre|montrer)\b.*\b(?:mon\s+)?profil\b",
            r"\bmon\s+profil\b",
            r"^moi$",
            r"^profil$",
            r"^ouvre\s+moi$",
        ),
    ),
    FunetFeature(
        action="CREATE_POST",
        name="Publier",
        synonyms=(
            "publie",
            "publier",
            "poste",
            "poster",
            "publication",
            "mets en ligne",
            "ecris une publication",
        ),
        confirm_message="J'ouvre la publication.",
        needs_param="text",
        param_prompt="Que souhaitez-vous publier ?",
        patterns=(
            r"^(?:publie(?:r)?|poste(?:r)?)\b",
            r"^ecris\s+une\s+publication\b",
            r"^mets\s+en\s+ligne\b",
            r"\b(?:je\s+veux|j\s+aimerais)\s+publier\b",
        ),
    ),
    FunetFeature(
        action="SEND_MESSAGE",
        name="Envoyer un message",
        synonyms=(
            "envoie",
            "envoyer",
            "ecris lui",
            "dis lui",
            "reponds lui",
            "message",
        ),
        confirm_message="J'envoie le message.",
        needs_param="text",
        param_prompt="Que souhaitez-vous envoyer ?",
        patterns=(
            r"^(?:envoie|envoyer|ecris|dis|reponds)\s+(?:un\s+message\s+)?(?:a|à)\s+\w+",
            r"^(?:ecris|dis|reponds|envoie)\s*(?:-| )?lui\b",
            r"^(?:envoie|envoyer)\s+(?:lui|le\s+message)\b",
            r"\becris\s+(?:a|à)\s+\w+",
        ),
    ),
    FunetFeature(
        action="SEARCH_USER",
        name="Rechercher",
        synonyms=(
            "cherche",
            "chercher",
            "trouve",
            "trouver",
            "recherche",
            "rechercher",
            "utilisateur",
        ),
        confirm_message="Je lance la recherche.",
        needs_param="query",
        param_prompt="Qui voulez-vous chercher ?",
        patterns=(
            r"^(?:cherche(?:r)?|trouve(?:r)?|recherche(?:r)?)\b",
            r"^ouvre\s+la\s+recherche\b",
            r"\b(?:cherche|trouve|recherche)\b.*\b(?:utilisateur|personne|membre|profil)\b",
        ),
    ),
)

ACTION_BY_NAME = {f.action: f for f in FUNET_FEATURES}
