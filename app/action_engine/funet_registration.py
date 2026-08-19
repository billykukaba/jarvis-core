"""Register FUNET ActionSpecs into the Advanced Action Catalog.

Source of NL patterns remains hosts/funet/feature_catalog for Étape 3
compatibility; this module enriches metadata (category, permissions, HITL).
"""

from __future__ import annotations

from app.action_engine.catalog import ActionCatalog
from app.action_engine.schemas import ActionCategory, ActionParamSpec, ActionSpec
from app.hosts.funet.feature_catalog import FUNET_FEATURES

_CATEGORY_BY_ACTION: dict[str, ActionCategory] = {
    "OPEN_HOME": ActionCategory.home,
    "OPEN_CHAT": ActionCategory.messaging,
    "OPEN_FLOW": ActionCategory.flow,
    "OPEN_DISCOVER": ActionCategory.navigation,
    "OPEN_FUSION": ActionCategory.fusion,
    "OPEN_ME": ActionCategory.profile,
    "CREATE_POST": ActionCategory.publications,
    "SEND_MESSAGE": ActionCategory.messaging,
    "SEARCH_USER": ActionCategory.search,
    "GO_BACK": ActionCategory.navigation,
    "CANCEL_ACTION": ActionCategory.meta,
    "OPEN_NOTIFICATIONS": ActionCategory.notifications,
    "OPEN_SETTINGS": ActionCategory.settings,
    "LOGOUT": ActionCategory.system,
}

_EXTRA_SPECS: tuple[ActionSpec, ...] = (
    ActionSpec(
        id="GO_BACK",
        name="Retour",
        description="Revenir à l'écran ou la page précédente.",
        category=ActionCategory.navigation,
        synonyms=(
            "retour",
            "retour arriere",
            "page precedente",
            "ecran precedent",
            "reviens",
            "revenir",
        ),
        patterns=(
            r"\b(?:retourne|retourner|reviens|revenir)\b.*\b(?:arriere|precedent|precedente)\b",
            r"\b(?:page|ecran)\s+precedent(?:e)?\b",
            r"\bretour\s+arriere\b",
            r"^retour$",
            r"^retourne$",
            r"^reviens$",
        ),
        permissions=("authenticated",),
        requires_confirmation=False,
        expected_result="navigation_pop_or_previous",
        confirm_message="Je reviens en arrière.",
        error_codes=("HOST_FAILED", "VALIDATION_FAILED"),
    ),
    ActionSpec(
        id="CANCEL_ACTION",
        name="Annuler",
        description="Annuler l'action en cours ou la proposition en attente.",
        category=ActionCategory.meta,
        synonyms=("annule", "annuler", "cancel", "laisse tomber", "oublie"),
        patterns=(
            r"^(?:annule(?:r)?|cancel)$",
            r"\b(?:laisse\s+tomber|oublie(?:\s+ca)?)\b",
            r"\bannule\s+(?:l\s+)?action\b",
        ),
        permissions=("authenticated",),
        requires_confirmation=False,
        expected_result="pending_cleared",
        confirm_message="D'accord, j'annule.",
        error_codes=("CANCELLED",),
    ),
    ActionSpec(
        id="OPEN_NOTIFICATIONS",
        name="Notifications",
        description="Ouvrir le centre de notifications FUNET.",
        category=ActionCategory.notifications,
        synonyms=("notifications", "alertes", "cloche"),
        patterns=(
            r"\b(?:ouvre|ouvrir|montre|montrer|affiche|afficher)\b.*\b(?:notifications?|alertes?)\b",
            r"^notifications?$",
            r"^alertes?$",
        ),
        permissions=("authenticated",),
        requires_confirmation=False,
        expected_result="notifications_opened",
        confirm_message="J'ouvre les notifications.",
    ),
    ActionSpec(
        id="OPEN_SETTINGS",
        name="Paramètres",
        description="Ouvrir les paramètres FUNET.",
        category=ActionCategory.settings,
        synonyms=("parametres", "settings", "reglages", "configuration"),
        patterns=(
            r"\b(?:ouvre|ouvrir|va|aller|vas)\b.*\b(?:parametres?|settings|reglages?|configuration)\b",
            r"^parametres?$",
            r"^settings$",
        ),
        permissions=("authenticated",),
        requires_confirmation=False,
        expected_result="settings_opened",
        confirm_message="J'ouvre les paramètres.",
    ),
    ActionSpec(
        id="LOGOUT",
        name="Déconnexion",
        description="Déconnecter l'utilisateur de FUNET.",
        category=ActionCategory.system,
        synonyms=("deconnexion", "deconnecter", "logout", "se deconnecter"),
        patterns=(
            r"\b(?:deconnecte(?:r)?|deconnexion|logout)\b",
            r"\bse\s+deconnecter\b",
        ),
        permissions=("authenticated",),
        requires_confirmation=True,
        expected_result="session_ended",
        confirm_message="Voulez-vous vraiment vous déconnecter ?",
        error_codes=("UNAUTHORIZED", "HOST_FAILED", "CANCELLED"),
    ),
)


def _feature_to_spec(feature) -> ActionSpec:
    params: list[ActionParamSpec] = []
    if feature.needs_param:
        params.append(
            ActionParamSpec(
                name=feature.needs_param,
                required=True,
                prompt=feature.param_prompt or "",
                description=f"Paramètre {feature.needs_param}",
            )
        )
    action_id = feature.action
    category = _CATEGORY_BY_ACTION.get(action_id, ActionCategory.navigation)
    requires_confirmation = action_id == "CREATE_POST"
    return ActionSpec(
        id=action_id,
        name=feature.name,
        description=f"Action FUNET : {feature.name}",
        category=category,
        synonyms=tuple(feature.synonyms),
        patterns=tuple(feature.patterns),
        params=tuple(params),
        permissions=("authenticated",),
        requires_confirmation=requires_confirmation,
        expected_result="host_ui_updated",
        confirm_message=feature.confirm_message,
        host="funet",
    )


def register_funet_actions(catalog: ActionCatalog) -> int:
    """Idempotent registration of all FUNET actions. Returns count registered."""
    specs = [_feature_to_spec(f) for f in FUNET_FEATURES]
    specs.extend(_EXTRA_SPECS)
    catalog.register_many(specs)
    return len(specs)
