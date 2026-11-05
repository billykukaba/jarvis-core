"""Living expression plan for OMNI's yellow 3D emoji face.

The face receives a situation and returns a visual plan. It has no human body,
writes no mesh, renders no frame, speaks no audio, and does not decide a mission.
"""

from __future__ import annotations

import re
from typing import Any

from app.group_funet.work import lip_sync
from app.group_personal.work import breathing_simulator, micro_expression
from app.personality.catalog import profile_by_name

_VOWELS = {"a": "A", "e": "E", "i": "I", "o": "O", "u": "U", "y": "I"}
_CONSONANTS = {
    "b": "M", "m": "M", "p": "M",
    "f": "F", "v": "F",
    "l": "L",
    "c": "S", "s": "S", "z": "S",
    "d": "T", "n": "T", "t": "T",
    "r": "R",
    "g": "K", "k": "K", "q": "K",
    "j": "J", "w": "U",
}
_FAMILIES: dict[str, tuple[str, ...]] = {
    "joie": ("sourire_naturel", "grand_sourire", "yeux_brillants", "excitation", "bonheur", "sourire_discret", "enthousiasme"),
    "rire": ("petit_rire", "rire_franc", "rire_incontrolable", "sourire_amuse", "rire_silencieux", "clin_oeil_humoristique"),
    "surprise": ("surprise_legere", "etonnement", "yeux_ouverts", "admiration", "emerveillement", "decouverte"),
    "reflexion": ("regard_concentre", "sourcils_rapproches", "yeux_haut", "reflexion_profonde", "analyse", "hesitation"),
    "tristesse": ("expression_douce", "regard_compatissant", "tristesse_legere", "larmes", "soutien", "reconfort"),
    "confiance": ("sourire_assure", "regard_attentif", "determine", "calme_assure", "approbation", "satisfaction"),
    "inquietude": ("preoccupe", "sourcils_releves", "serieux_prudent", "doute", "attention", "vigilance"),
    "espieglerie": ("clin_oeil", "sourire_en_coin", "regard_malicieux", "taquin", "amuse"),
    "calme": ("yeux_detendus", "sourire_paisible", "respiration_douce", "repose", "attentif"),
    "serieux": ("regard_determine", "professionnel", "concentration", "avertissement", "fermete"),
    "affection": ("yeux_attendris", "sourire_reconnaissant", "joie_chaleureuse", "gratitude", "bienveillance"),
    "doute": ("tete_inclinee", "sourcils_asymetriques", "regard_interrogatif", "perplexe", "clarification"),
}
_BY_NAME = {name: family for family, names in _FAMILIES.items() for name in names}
_LOOK = {
    "joie": {"sourire": 0.72, "sourcils": 0.08, "yeux": 0.86, "joues": 0.46, "tete": 0.0, "regard_y": 0.06, "bouche": "sourire", "asymetrie": 0.0},
    "rire": {"sourire": 0.88, "sourcils": 0.04, "yeux": 0.5, "joues": 0.82, "tete": 0.04, "regard_y": 0.02, "bouche": "rire", "asymetrie": 0.0},
    "surprise": {"sourire": 0.18, "sourcils": 0.62, "yeux": 1.0, "joues": 0.12, "tete": 0.02, "regard_y": 0.12, "bouche": "O", "asymetrie": 0.0},
    "reflexion": {"sourire": 0.06, "sourcils": -0.28, "yeux": 0.7, "joues": 0.0, "tete": 0.06, "regard_y": -0.18, "bouche": "ferme", "asymetrie": 0.05},
    "tristesse": {"sourire": 0.02, "sourcils": 0.36, "yeux": 0.58, "joues": 0.0, "tete": 0.08, "regard_y": 0.1, "bouche": "baisse", "asymetrie": 0.0},
    "confiance": {"sourire": 0.46, "sourcils": 0.0, "yeux": 0.8, "joues": 0.22, "tete": 0.0, "regard_y": 0.04, "bouche": "sourire", "asymetrie": 0.0},
    "inquietude": {"sourire": 0.0, "sourcils": 0.42, "yeux": 0.74, "joues": 0.0, "tete": 0.02, "regard_y": 0.08, "bouche": "serre", "asymetrie": 0.08},
    "espieglerie": {"sourire": 0.52, "sourcils": 0.32, "yeux": 0.78, "joues": 0.3, "tete": 0.06, "regard_y": 0.04, "bouche": "coin", "asymetrie": 0.22},
    "calme": {"sourire": 0.3, "sourcils": 0.0, "yeux": 0.68, "joues": 0.1, "tete": 0.0, "regard_y": 0.02, "bouche": "paisible", "asymetrie": 0.0},
    "serieux": {"sourire": 0.06, "sourcils": -0.22, "yeux": 0.72, "joues": 0.0, "tete": 0.0, "regard_y": 0.0, "bouche": "ferme", "asymetrie": 0.0},
    "affection": {"sourire": 0.64, "sourcils": 0.06, "yeux": 0.76, "joues": 0.4, "tete": 0.02, "regard_y": 0.08, "bouche": "sourire", "asymetrie": 0.0},
    "doute": {"sourire": 0.04, "sourcils": 0.28, "yeux": 0.8, "joues": 0.0, "tete": 0.18, "regard_y": 0.06, "bouche": "question", "asymetrie": 0.4},
}
_FAMILY_FACE = {
    "professionnelle": {"expression": "sourire_discret", "motion": "elegant", "smile": 0.32, "speed": 0.85, "wink": False},
    "chaleureuse": {"expression": "sourire_naturel", "motion": "doux", "smile": 0.7, "speed": 0.9, "wink": False},
    "intellectuelle": {"expression": "regard_concentre", "motion": "stable", "smile": 0.12, "speed": 0.8, "wink": False},
    "pédagogique": {"expression": "regard_attentif", "motion": "pose", "smile": 0.4, "speed": 0.85, "wink": False},
    "créative": {"expression": "emerveillement", "motion": "mesure", "smile": 0.42, "speed": 0.9, "wink": False},
    "humoristique": {"expression": "sourire_en_coin", "motion": "leger", "smile": 0.55, "speed": 1.0, "wink": True},
    "stratégique": {"expression": "professionnel", "motion": "stable", "smile": 0.12, "speed": 0.8, "wink": False},
    "conversationnelle": {"expression": "attentif", "motion": "naturel", "smile": 0.3, "speed": 1.0, "wink": False},
    "relationnelle": {"expression": "expression_douce", "motion": "doux", "smile": 0.36, "speed": 0.85, "wink": False},
    "technologique": {"expression": "concentration", "motion": "stable", "smile": 0.1, "speed": 0.9, "wink": False},
    "discernement": {"expression": "calme_assure", "motion": "pose", "smile": 0.22, "speed": 0.8, "wink": False},
}
_NAMED = {
    "Le Majordome d'Élite": {"expression": "sourire_discret", "motion": "elegant", "smile": 0.28, "speed": 0.75, "wink": False},
    "Le Gentleman Spirituel": {"expression": "sourire_en_coin", "motion": "leger", "smile": 0.48, "speed": 1.0, "wink": True},
    "Le Professeur": {"expression": "regard_attentif", "motion": "pose", "smile": 0.34, "speed": 0.85, "wink": False},
    "Le Visionnaire": {"expression": "emerveillement", "motion": "mesure", "smile": 0.4, "speed": 0.8, "wink": False},
    "Le Gestionnaire de Crise": {"expression": "professionnel", "motion": "stable", "smile": 0.08, "speed": 0.7, "wink": False},
    "Le Compagnon Bienveillant": {"expression": "sourire_naturel", "motion": "doux", "smile": 0.72, "speed": 0.9, "wink": False},
}
_SITUATIONS = {
    "accueil": "sourire_naturel",
    "commande": "regard_concentre",
    "explication": "professionnel",
    "decouverte": "emerveillement",
    "plaisanterie": "sourire_en_coin",
    "tristesse": "regard_compatissant",
    "incomprehension": "regard_interrogatif",
    "terminee": "satisfaction",
    "confirmation": "attentif",
}
_YELLOW = {"jaune", "jaune_dore", "jaune_clair"}
_EYES = {"rond", "doux", "vifs"}
_SMILES = {"discret", "naturel", "large"}
_BROWS = {"fins", "naturels", "marques"}
_TEXTURES = {"mat", "doux", "brillant"}


def families() -> dict[str, tuple[str, ...]]:
    return {key: value for key, value in _FAMILIES.items()}


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value.lower() if isinstance(value, str) else ""


def _choice(value: Any, allowed: set[str], default: str) -> tuple[str, bool]:
    if isinstance(value, str) and value in allowed:
        return value, True
    if value in {None, ""}:
        return default, True
    return default, False


def _unit(value: Any, default: float, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(low, min(high, float(value)))


def _situation(payload: dict[str, Any]) -> str:
    named = payload.get("situation")
    if isinstance(named, str) and named in _SITUATIONS:
        return named
    text = _text(payload)
    if any(token in text for token in ("supprime", "publie", "envoie", "paie")):
        return "confirmation"
    if any(token in text for token in ("stress", "triste")):
        return "tristesse"
    words = set(re.findall(r"[a-zà-ÿ]+", text))
    if "comprends" in words and "pas" in words or "quoi" in words or "hein" in words:
        return "incomprehension"
    if "plaisant" in text or "blague" in text:
        return "plaisanterie"
    if "bonjour" in text or "salut" in text:
        return "accueil"
    if "rapidement" in text:
        return "commande"
    if payload.get("done") is True:
        return "terminee"
    if payload.get("discovered") is True:
        return "decouverte"
    return "explication" if text else "accueil"


def _style(payload: dict[str, Any]) -> dict[str, Any] | None:
    profile = profile_by_name(str(payload.get("profile") or ""))
    if profile is None:
        return None
    style = dict(_FAMILY_FACE[profile["family"]])
    named = _NAMED.get(profile["name"])
    if named:
        style.update(named)
    if profile["humor"] == "off":
        style["wink"] = False
    if profile["concise"]:
        style["motion"] = "stable"
        style["smile"] = min(float(style["smile"]), 0.25)
    style["name"] = profile["name"]
    style["family"] = profile["family"]
    return style


def _expression(payload: dict[str, Any], situation: str, style: dict[str, Any] | None) -> str:
    if situation == "confirmation":
        return "attentif"
    previous = payload.get("previous") if isinstance(payload.get("previous"), str) else ""
    named = isinstance(payload.get("situation"), str) and payload.get("situation") in _SITUATIONS
    reason = named or bool(_text(payload)) or payload.get("done") is True or payload.get("discovered") is True
    if previous in _BY_NAME and (payload.get("hold") is True or not reason):
        return previous
    if payload.get("listening") is True and not payload.get("speaking") and situation in {"accueil", "explication", "commande"}:
        return "attentif"
    text = _text(payload)
    if any(token in text for token in ("calcule", "calcul", "combien")) and situation not in {"tristesse", "incomprehension"}:
        return "regard_concentre"
    if any(token in text for token in ("peut-être", "peut-etre", "ou bien", "ambigu")) and situation == "explication":
        return "perplexe"
    if situation == "plaisanterie" and style and style["wink"]:
        return "clin_oeil"
    if situation == "accueil" and style:
        return str(style["expression"])
    if situation == "commande" and payload.get("confirmed") is True:
        return "satisfaction"
    return _SITUATIONS[situation]


def _beats(payload: dict[str, Any], style: dict[str, Any] | None) -> list[str] | None:
    segments = payload.get("segments")
    if not isinstance(segments, list) or not segments or not all(isinstance(part, str) for part in segments):
        return None
    beats: list[str] = []
    for part in segments:
        piece = {key: value for key, value in payload.items() if key not in {"text", "previous", "hold", "segments"}}
        piece["text"] = part
        beats.append(_expression(piece, _situation(piece), style))
    return beats


def _visemes(text: str, laugh: bool) -> list[str]:
    if not text.strip():
        return []
    marks = ["rest"]
    for char in text.lower():
        if char in _VOWELS:
            marks.append("rire" if laugh and _VOWELS[char] in {"A", "E", "O"} else _VOWELS[char])
        elif char in _CONSONANTS:
            marks.append(_CONSONANTS[char])
        elif char in ",.;!?":
            marks.append("rest")
    marks.append("rest")
    return marks


def _level(payload: dict[str, Any]) -> int:
    device = payload.get("device")
    if device == "high":
        return 4
    if device == "low":
        return 2
    if device == "minimal":
        return 1
    return 3


def _parameters(expression: str, style: dict[str, Any] | None, payload: dict[str, Any], situation: str, intensity: float) -> dict[str, Any]:
    family = _BY_NAME[expression]
    look = dict(_LOOK[family])
    index = _FAMILIES[family].index(expression)
    look["sourire"] = max(0.0, min(1.0, look["sourire"] + (index - 2) * 0.04))
    if style and situation == "accueil":
        look["sourire"] = round((look["sourire"] + float(style["smile"])) / 2, 3)
    if "?" in _text(payload) and situation != "confirmation":
        look["sourcils"] = min(1.0, look["sourcils"] + 0.25)
    if payload.get("listening") is True and not payload.get("speaking"):
        look["regard_y"] = 0.16
    if expression == "clin_oeil":
        look["clin"] = True
    else:
        look["clin"] = False
    if situation == "confirmation":
        look.update({"sourire": 0.08, "sourcils": 0.02, "yeux": 0.8, "joues": 0.0, "bouche": "ferme", "clin": False, "asymetrie": 0.0})
    scale = 0.45 + intensity
    for key in ("sourire", "joues"):
        look[key] = round(max(0.0, min(1.0, look[key] * scale)), 3)
    look["sourcils"] = round(max(-1.0, min(1.0, look["sourcils"] * scale)), 3)
    speed = float(style["speed"]) if style else 1.0
    return {
        "sourire": look["sourire"],
        "regard": {"x": 0.0, "y": look["regard_y"], "intensite": 0.45 if payload.get("listening") is True else 0.3},
        "sourcils": look["sourcils"],
        "asymetrie": look["asymetrie"],
        "bouche": look["bouche"],
        "yeux": look["yeux"],
        "joues": look["joues"],
        "tete": look["tete"],
        "respiration": 0.65 if family == "calme" else 1.0,
        "vitesse": speed,
        "fluidite": 0.85,
        "clin": look["clin"],
    }


def _transition(previous: str, expression: str, level: int, speed: float, intensity: float) -> dict[str, Any]:
    same = previous == expression
    duration = max(180, int((200 if same else 480) / speed))
    if same or level < 2:
        steps = [{"expression": expression, "weight": 1.0}]
    elif level >= 4:
        steps = [
            {"expression": previous, "weight": 1.0},
            {"expression": previous, "weight": 0.5},
            {"expression": expression, "weight": 0.5},
            {"expression": expression, "weight": 1.0},
        ]
    else:
        steps = [
            {"expression": previous, "weight": 0.65},
            {"expression": expression, "weight": 0.35},
        ]
    return {"duration_ms": duration, "speed": speed, "intensity": intensity, "steps": steps, "abrupt": False}


def present(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    situation = _situation(data)
    style = _style(data)
    beats = _beats(data, style)
    expression = beats[-1] if beats else _expression(data, situation, style)
    if situation == "confirmation":
        expression = "attentif"
        sequence = ["attentif"]
    elif situation == "commande" and data.get("confirmed") is True and not beats:
        expression = "satisfaction"
        sequence = ["regard_concentre", "satisfaction"]
    else:
        sequence = beats or [expression]
    family = _BY_NAME[expression]
    previous = data.get("previous") if isinstance(data.get("previous"), str) and data.get("previous") in _BY_NAME else sequence[0]
    speaking = data.get("speaking") is True
    interrupted = data.get("interrupt") is True
    if interrupted:
        speaking = False
    listening = data.get("listening") is True and not speaking
    text = data.get("text") if isinstance(data.get("text"), str) else ""
    supplied = data.get("visemes")
    from_audio = isinstance(supplied, list) and bool(supplied) and all(isinstance(mark, str) for mark in supplied)
    if interrupted or not speaking:
        visemes: list[str] = []
    elif from_audio:
        visemes = [str(mark) for mark in supplied]
    else:
        visemes = _visemes(text, family == "rire")
    sync = lip_sync(data)[1]
    breath = breathing_simulator({"text": text or "."})[1]
    blinks = micro_expression({"interval_ms": data.get("interval_ms") or 4000})[1]
    level = _level(data)
    intensity = _unit(data.get("intensity"), 0.5, 0.0, 1.0)
    speed = _unit(data.get("animation_speed"), float(style["speed"]) if style else 1.0, 0.6, 1.4)
    parameters = _parameters(expression, style, data, situation, intensity)
    parameters["vitesse"] = speed
    transition = _transition(previous, expression, level, speed, intensity)
    color, color_accepted = _choice(data.get("color"), _YELLOW, "jaune")
    eyes, eyes_accepted = _choice(data.get("eyes"), _EYES, "rond")
    smile_shape, smile_accepted = _choice(data.get("smile"), _SMILES, "naturel")
    brows, brows_accepted = _choice(data.get("brows"), _BROWS, "naturels")
    texture, texture_accepted = _choice(data.get("texture"), _TEXTURES, "doux")
    eye_size = _unit(data.get("eye_size"), 1.0, 0.8, 1.2)
    brightness = _unit(data.get("brightness"), 0.9, 0.7, 1.0)
    if situation == "confirmation":
        state = "confirmation"
    elif speaking:
        state = "reponse"
    elif listening:
        state = "ecoute"
    elif text or data.get("thinking") is True:
        state = "reflexion"
    else:
        state = "vie"
    played = level >= 3 and speaking and not interrupted
    return {
        "status": "COMPLETED",
        "result": {
            "identity": "emoji_jaune",
            "human_body": False,
            "feels_emotion": False,
            "conscience": False,
            "family": family,
            "expression": expression,
            "sequence": sequence,
            "situation": situation,
            "state": state,
            "previous": previous,
            "duration_ms": transition["duration_ms"],
            "abrupt": False,
            "transition": transition,
            "parametres": parameters,
            "life": {
                "breathing": True,
                "blinks": True,
                "blink_every_ms": 4200,
                "blink_at_end": text.rstrip().endswith((".", "!", "?")),
                "gaze": True,
                "brows": True,
                "head": level >= 2,
                "cheeks": level >= 2,
                "mouth_rest": True,
                "posture": level >= 2,
                "amplitude": 0.12 if level < 4 else 0.2,
                "tiring": False,
                "blinks_ms": blinks.get("blinks_ms"),
                "pauses": breath.get("pauses"),
                "frames_rendered": False,
            },
            "mouth": {
                "visemes": visemes,
                "speaking": speaking,
                "played": played,
                "random": False,
                "from_audio": from_audio,
                "aligned": sync.get("aligned") is True,
                "voice_synced": from_audio or sync.get("aligned") is True,
                "offset_ms": sync.get("offset_ms"),
                "audio_written": False,
                "closure": "rest",
            },
            "listening": listening,
            "executed_shown": False,
            "blocks_command": False,
            "controls_intelligence": False,
            "level": level,
            "layers": {
                "vie": True,
                "expression": level >= 2,
                "communication": level >= 3,
                "cinematique": level >= 4,
            },
            "gpu_used": False,
            "battery_measured": False,
            "style": {
                "eyes": eyes,
                "eyes_accepted": eyes_accepted,
                "eye_size": eye_size,
                "smile_shape": smile_shape,
                "smile_accepted": smile_accepted,
                "brows": brows,
                "brows_accepted": brows_accepted,
                "texture": texture,
                "texture_accepted": texture_accepted,
                "brightness": brightness,
                "color": color,
                "color_accepted": color_accepted,
                "intensity": intensity,
                "animation_speed": speed,
                "profile_applied": style is not None,
                "profile": style["name"] if style else "",
                "motion": style["motion"] if style else "naturel",
            },
            "recognizable": True,
            "mesh_generated": False,
            "frames_rendered": False,
            "diagnosis": False,
        },
    }
