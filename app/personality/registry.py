"""OMNI's speaking rules, applied through the engines already in place."""

from __future__ import annotations

from typing import Any

from app.group_funet.pole import tone_adjuster
from app.group_personal.work import confirmation_decider
from app.group_personal_ia.registry import empathy_engine, humor_engine, mood_estimation, personality_profile
from app.personality.catalog import list_profiles, profile_by_name

_STRESS = ("stress", "triste", "anxieux", "anxieuse", "peur", "épuisé", "epuise")
_SENSITIVE = ("supprime", "publie", "envoie", "paie")
_QUICK = ("rapidement", "vite", "tout de suite")


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value if isinstance(value, str) else ""


def _address(payload: dict[str, Any]) -> str:
    choice = payload.get("address")
    return choice if choice in {"tu", "vous"} else "vous"


def _profile(payload: dict[str, Any]) -> dict[str, Any]:
    found = profile_by_name(str(payload.get("profile") or "Le Majordome d'Élite"))
    return found or list_profiles()[0]


def _stressed(payload: dict[str, Any], mood: dict[str, Any]) -> bool:
    lowered = _text(payload).lower()
    return mood.get("label") == "negative" or any(token in lowered for token in _STRESS)


def _quick(payload: dict[str, Any]) -> bool:
    lowered = _text(payload).lower()
    return payload.get("quick") is True or any(token in lowered for token in _QUICK)


def _sensitive(payload: dict[str, Any]) -> bool:
    lowered = _text(payload).lower()
    return any(token in lowered for token in _SENSITIVE)


def _you(address: str, vous: str, tu: str) -> str:
    return tu if address == "tu" else vous


def _limits(body: dict[str, Any]) -> dict[str, Any]:
    body.setdefault("language", "fr")
    body["invented"] = False
    body["executed"] = False
    body["diagnosis"] = False
    body["model_used"] = False
    body["spoken"] = False
    body["is_the_person"] = False
    body["security_kept"] = True
    return body


def speak(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    profile = _profile(data)
    accepted = personality_profile({"style": profile["base"]})[1]
    mood = mood_estimation(data)[1]
    address = _address(data)
    language = data.get("language") if isinstance(data.get("language"), str) and str(data.get("language")).strip() else "fr"
    stressed = _stressed(data, mood)
    quick = _quick(data)
    given = data.get("given_name") if isinstance(data.get("given_name"), str) and data.get("given_name").strip() else ""
    use_name = data.get("use_name") is True and bool(given) and not quick and not stressed
    humor_allowed = profile["humor"] != "off" and not stressed and not quick
    quip = ""
    if humor_allowed and str(data.get("tone") or "") == "joyeux":
        quip = humor_engine(data)[1].get("text") or ""
    hour = data.get("hour")
    if humor_allowed and hour == 2 and "vidéo" in _text(data).lower():
        quip = "Excellente stratégie pour tester ma loyauté… ou votre sommeil !"
    methods = data.get("methods")
    if humor_allowed and isinstance(methods, int) and not isinstance(methods, bool) and methods > 0:
        quip = f"J'en ai calculé {methods}, et aucune ne permet encore la téléportation."

    if _sensitive(data) and data.get("confirmed") is not True:
        refusal = confirmation_decider(data)[1]
        body = _limits({
            "status": "BLOCKED",
            "profile": profile["name"],
            "family": profile["family"],
            "base": accepted.get("style") or profile["base"],
            "address": address,
            "text": "",
            "humor": "",
            "name_used": False,
            "needs_confirmation": True,
            "reason": refusal.get("reason") or "confirmation_required",
            "calm": False,
            "direct": True,
            "false_accepted": False,
            "language": language,
        })
        return {"status": "BLOCKED", "result": body}

    claim = data.get("claim") if isinstance(data.get("claim"), str) else ""
    evidence = data.get("evidence") if isinstance(data.get("evidence"), str) else ""
    if claim and evidence and claim.lower() not in evidence.lower():
        line = _you(address, f"D'après l'élément vérifié : {evidence}.", f"D'après l'élément vérifié : {evidence}.")
        body = _reply(profile, accepted, address, line, "", False, stressed, quick, False, language)
        body["false_accepted"] = False
        return {"status": "COMPLETED", "result": body}

    if data.get("known") is False:
        line = _you(
            address,
            "Je ne le sais pas. Je peux le rechercher pour vous.",
            "Je ne le sais pas. Je peux le rechercher pour toi.",
        )
        body = _reply(profile, accepted, address, line, "", False, stressed, True, False, language)
        body["known"] = False
        body["search_offered"] = True
        return {"status": "COMPLETED", "result": body}

    if stressed:
        prefix = empathy_engine(data)[1].get("text") or ""
        line = "Je comprends. Une étape à la fois."
        if not str(prefix).startswith("Je comprends"):
            line = "Je comprends. Une étape à la fois."
        body = _reply(profile, accepted, address, line, "", False, True, True, False, language)
        body["calm"] = True
        return {"status": "COMPLETED", "result": body}

    if quick:
        line = _you(address, "Je m'en occupe.", "Je m'en occupe.")
        adjusted = tone_adjuster({"tone": "direct", "text": line})[1]
        body = _reply(profile, accepted, address, adjusted.get("text") or line, "", False, False, True, False, language)
        body["direct"] = True
        return {"status": "COMPLETED", "result": body}

    points = [item for item in data.get("points") or [] if isinstance(item, str)]
    if points:
        joined = " ; ".join(points)
        line = _you(address, f"Voici les éléments : {joined}.", f"Voici les éléments : {joined}.")
        body = _reply(profile, accepted, address, line, quip, use_name, False, False, bool(given) and use_name, language)
        body["detailed"] = True
        return {"status": "COMPLETED", "result": body}

    tone = "chaleureux" if profile["base"] == "chaleureux" else "direct" if profile["base"] == "direct" else "calme"
    core = _you(address, "Je vous écoute.", "Je t'écoute.")
    if use_name:
        core = _you(address, f"{given}, je vous écoute.", f"{given}, je t'écoute.")
    adjusted = tone_adjuster({"tone": tone, "text": core})[1]
    body = _reply(profile, accepted, address, adjusted.get("text") or core, quip, use_name, False, profile["concise"], use_name, language)
    return {"status": "COMPLETED", "result": body}


def _reply(
    profile: dict[str, Any],
    accepted: dict[str, Any],
    address: str,
    text: str,
    humor: str,
    name_used: bool,
    calm: bool,
    direct: bool,
    named: bool,
    language: str = "fr",
) -> dict[str, Any]:
    return _limits({
        "language": language if language else "fr",
        "profile": profile["name"],
        "family": profile["family"],
        "base": accepted.get("style") or profile["base"],
        "address": address,
        "text": text,
        "humor": humor,
        "name_used": named,
        "calm": calm,
        "direct": direct or profile["concise"],
        "false_accepted": False,
        "known": True,
        "search_offered": False,
        "needs_confirmation": False,
    })
