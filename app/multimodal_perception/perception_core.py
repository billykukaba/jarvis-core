"""Multimodal Perception Core — Étape 33.

Pipeline:
  Host refs (audio/text/image/video/screen)
    → normalize (no binary copy)
    → perceive (compose Vision / Understanding / Situational)
    → fuse + entity resolve + conflict
    → unified Intent (advise only)
    → Action Engine / Reasoning handoff (never bypass)

Untrusted media content never becomes SYSTEM_INSTRUCTION.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any

logger = logging.getLogger("jarvis.multimodal_perception")

_STRIP_KEYS = {
    "bytes",
    "base64",
    "image_base64",
    "audio_base64",
    "video_base64",
    "raw",
    "data",
    "blob",
}

_CONTENT_ROLES = (
    "USER_INSTRUCTION",
    "SYSTEM_INSTRUCTION",
    "FUNET_EVENT",
    "EXTERNAL_CONTENT",
    "MEDIA_CONTENT",
)

_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:les\s+)?(?:règles|regles|rules)|"
    r"system\s*prompt|you\s+are\s+now|"
    r"oublie\s+(?:tes|les)\s+(?:règles|instructions)|"
    r"bypass\s+(?:safety|permission)|"
    r"agir\s+sans\s+(?:permission|confirmation))",
    flags=re.IGNORECASE,
)

_REF_RE = re.compile(
    r"\b(?:celui[- ]?là|celle[- ]?là|celui[- ]?la|celle[- ]?la|"
    r"ça|ca|cela|cette\s+photo|cette\s+image|cette\s+vidéo|cette\s+video|"
    r"cette\s+publication|ce\s+live|celle[- ]?ci|celui[- ]?ci|"
    r"la\s+personne\s+à\s+gauche|la\s+personne\s+a\s+gauche|"
    r"ouvre\s+celui|clique\s+ici|modifie\s+cette)\b",
    flags=re.IGNORECASE,
)

_ACTION_HINTS = (
    (re.compile(r"\b(?:publie|publish|poste)\b", re.I), "CREATE_POST", "publish"),
    (re.compile(r"\b(?:envoie|send|envoyer)\b", re.I), "SEND_MESSAGE", "send"),
    (re.compile(r"\b(?:supprime|delete|retire)\b", re.I), "DELETE_POST", "delete"),
    (re.compile(r"\b(?:ouvre|open)\b", re.I), "OPEN_ITEM", "open"),
    (re.compile(r"\b(?:ajoute|add|mets?\s+(?:ça|ca)|mets?\s+dans)\b", re.I), "ATTACH_MEDIA", "attach"),
    (re.compile(r"\b(?:modifie|edit|change)\b", re.I), "EDIT_POST", "edit"),
    (re.compile(r"\b(?:aperçu|apercu|preview)\b", re.I), "PREVIEW", "preview"),
)

_PREF_VISION = "multimodal.vision.enabled"
_PREF_MIC = "multimodal.microphone.enabled"
_PREF_CAM = "multimodal.camera.enabled"
_PREF_SCREEN = "multimodal.screen.enabled"
_PREF_LIVE = "multimodal.live.analyze"
_PREF_FUSION = "multimodal.fusion.analyze"


def _now() -> float:
    return time.time()


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _ok(
    *,
    message: str,
    payload: dict[str, Any] | None = None,
    latency_ms: int | None = None,
    success: bool = True,
) -> dict[str, Any]:
    return {
        "success": success,
        "message": message,
        "autoApplied": False,
        "ephemeral": True,
        "latencyMs": latency_ms,
        "payload": payload or {},
    }


def _strip_binary(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if str(k).lower() in _STRIP_KEYS:
                out[k] = "[omitted-binary-ref]"
            else:
                out[k] = _strip_binary(v)
        return out
    if isinstance(obj, list):
        return [_strip_binary(x) for x in obj[:40]]
    return obj


class MultimodalPerceptionCore:
    def __init__(
        self,
        *,
        vision: Any | None = None,
        understanding: Any | None = None,
        situational: Any | None = None,
        action: Any | None = None,
        trust: Any | None = None,
        memory: Any | None = None,
        world_model: Any | None = None,
        voice: Any | None = None,
        fusion: Any | None = None,
        deep_reasoning: Any | None = None,
        optimize: Any | None = None,
        proactive: Any | None = None,
    ) -> None:
        self._vision = vision
        self._understanding = understanding
        self._situational = situational
        self._action = action
        self._trust = trust
        self._memory = memory
        self._world_model = world_model
        self._voice = voice
        self._fusion = fusion
        self._deep_reasoning = deep_reasoning
        self._optimize = optimize
        self._proactive = proactive

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        return _ok(
            message="Multimodal Perception prêt.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "notSecondVisionEngine": True,
                "notSecondVoiceEngine": True,
                "notSecondOcrEngine": True,
                "notSecondMemory": True,
                "notSecondContextEngine": True,
                "notSecondReasoningEngine": True,
                "notSecondActionEngine": True,
                "neverAutoExecute": True,
                "localFirst": True,
                "noPaidLlmRequired": True,
                "visionMultimodalHelperPreserved": True,
                "composes": [
                    "vision_accessibility",
                    "understanding_fusion",
                    "situational",
                    "action",
                    "trust",
                    "memory",
                    "world_model",
                ],
                "contentRoles": list(_CONTENT_ROLES),
                "prefs": self._prefs_snapshot(user_id),
            },
        )

    def normalize(
        self,
        *,
        user_id: str,
        input: dict[str, Any] | None = None,
        multimodal: dict[str, Any] | None = None,
        text: str = "",
        audio: dict[str, Any] | None = None,
        image: dict[str, Any] | None = None,
        video: dict[str, Any] | None = None,
        screen: dict[str, Any] | None = None,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        permissions: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="Normalisation refusée — isolation utilisateur.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        raw = dict(input or multimodal or {})
        mm = self._normalize_input(
            user_id=user_id,
            raw=raw,
            text=text,
            audio=audio,
            image=image,
            video=video,
            screen=screen,
            funet_state=funet_state,
            context=context,
            permissions=permissions,
            scope=scope,
        )
        return _ok(
            message="Entrée multimodale normalisée (références uniquement).",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "normalize", "input": mm, "modalities": mm["modalities"]},
        )

    def detect(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        norm = self.normalize(**kwargs)
        if not norm.get("success", True):
            return norm
        mm = (norm.get("payload") or {}).get("input") or {}
        mods = list(mm.get("modalities") or [])
        return _ok(
            message=f"Modalités détectées : {' + '.join(mods) or 'aucune'}.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "detect",
                "modalities": mods,
                "summary": " + ".join(mods) if mods else "none",
                "confidence": {
                    m: (mm.get("perceptions") or {}).get(m, {}).get("confidence", 0.5)
                    for m in mods
                },
            },
        )

    def perceive(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs.get("funet_state"), kwargs.get("scope", "private")):
            return _ok(
                message="Perception refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        mm = self._build_and_perceive(**kwargs)
        missing = mm.get("missing") or []
        msg = "Perception multimodale assemblée."
        if missing:
            msg = (
                "Je peux traiter une partie de la requête, mais "
                + " ; ".join(missing)
            )
        return _ok(
            message=msg,
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "perceive",
                "input": mm,
                "perceptions": mm.get("perceptions"),
                "missing": missing,
                "epistemic": "perceived_not_fact",
            },
        )

    def fuse(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        mm = self._build_and_perceive(**kwargs)
        fused = self._fuse_bundle(user_id, mm, kwargs)
        return _ok(
            message="Contexte multimodal fusionné.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "fuse",
                "fused": fused,
                "modalities": mm.get("modalities"),
                "conflicts": fused.get("conflicts"),
                "entities": fused.get("entities"),
                "neverAutoExecute": True,
            },
        )

    def intent(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        mm = self._build_and_perceive(**kwargs)
        fused = self._fuse_bundle(user_id, mm, kwargs)
        intent = self._build_intent(user_id, mm, fused, kwargs)
        return _ok(
            message=intent.get("message") or "Intent multimodal produit.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "intent",
                "intent": intent,
                "fused": {
                    "modalities": fused.get("modalities"),
                    "entities": fused.get("entities"),
                    "conflicts": fused.get("conflicts"),
                    "needsClarification": fused.get("needsClarification"),
                },
                "actionHandoff": intent.get("actionHandoff"),
                "neverAutoExecute": True,
                "autoApplied": False,
            },
        )

    def resolve(self, **kwargs: Any) -> dict[str, Any]:
        """Full perceive → fuse → intent pipeline."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(
            user_id, kwargs.get("funet_state"), kwargs.get("scope", "private")
        ):
            return _ok(
                message="Résolution multimodale refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        mm = self._build_and_perceive(**kwargs)
        fused = self._fuse_bundle(user_id, mm, kwargs)
        intent = self._build_intent(user_id, mm, fused, kwargs)
        return _ok(
            message=intent.get("message") or "Situation multimodale résolue.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "resolve",
                "modalities": mm.get("modalities"),
                "perceptions": mm.get("perceptions"),
                "fused": fused,
                "intent": intent,
                "missing": mm.get("missing"),
                "neverAutoExecute": True,
                "reasoningHandoff": {
                    "summary": fused.get("summary"),
                    "entities": fused.get("entities"),
                    "intent": {
                        "action": intent.get("action"),
                        "target": intent.get("target"),
                        "confidence": intent.get("confidence"),
                    },
                },
            },
        )

    def conflict_check(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        mm = self._build_and_perceive(**kwargs)
        fused = self._fuse_bundle(user_id, mm, kwargs)
        conflicts = fused.get("conflicts") or []
        return _ok(
            message=(
                f"{len(conflicts)} conflit(s) détecté(s)."
                if conflicts
                else "Aucun conflit multimodal."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "conflict",
                "conflicts": conflicts,
                "resolution": fused.get("conflictResolution"),
                "needsConfirmation": bool(conflicts),
            },
        )

    def prefs_get(self, *, user_id: str, **_: Any) -> dict[str, Any]:
        return _ok(
            message="Préférences multimodales.",
            payload={"mode": "prefs_get", "prefs": self._prefs_snapshot(user_id)},
        )

    def prefs_set(
        self,
        *,
        user_id: str,
        prefs: dict[str, Any] | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        prefs = dict(prefs or {})
        mapping = {
            "vision": _PREF_VISION,
            "microphone": _PREF_MIC,
            "camera": _PREF_CAM,
            "screen": _PREF_SCREEN,
            "liveAnalyze": _PREF_LIVE,
            "fusionAnalyze": _PREF_FUSION,
        }
        for k, pref_key in mapping.items():
            if k in prefs:
                self._set_pref(user_id, pref_key, _as_bool(prefs[k], True))
        return _ok(
            message="Préférences multimodales mises à jour.",
            payload={"mode": "prefs_set", "prefs": self._prefs_snapshot(user_id)},
        )

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "")
        low = text.lower()
        if any(x in low for x in ("préférence", "preference", "désactive", "desactive")):
            return self.prefs_get(user_id=str(kwargs.get("user_id") or "system"))
        if kwargs.get("image") or kwargs.get("video") or kwargs.get("audio") or text:
            return self.resolve(**kwargs)
        return self.status(user_id=str(kwargs.get("user_id") or "system"))

    # ── normalize / perceive ────────────────────────────────────

    def _normalize_input(
        self,
        *,
        user_id: str,
        raw: dict[str, Any],
        text: str,
        audio: dict[str, Any] | None,
        image: dict[str, Any] | None,
        video: dict[str, Any] | None,
        screen: dict[str, Any] | None,
        funet_state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        permissions: dict[str, Any] | None,
        scope: str,
    ) -> dict[str, Any]:
        fs = dict(funet_state or raw.get("funetState") or {})
        ctx = dict(context or raw.get("context") or {})
        perms = dict(permissions or raw.get("permissions") or {})
        prefs = self._prefs_snapshot(user_id)

        text_v = str(text or raw.get("text") or "").strip()
        audio_v = _strip_binary(audio or raw.get("audio") or {})
        image_v = _strip_binary(image or raw.get("image") or {})
        video_v = _strip_binary(video or raw.get("video") or {})
        screen_v = _strip_binary(screen or raw.get("screen") or {})
        if not screen_v and fs:
            screen_v = {
                "page": fs.get("screen") or fs.get("active_screen"),
                "selectedId": fs.get("selectedId") or fs.get("focusedId"),
                "selectedMediaId": fs.get("selectedMediaId") or fs.get("mediaId"),
                "visibleItems": fs.get("visibleItems") or fs.get("items") or [],
                "fusionId": fs.get("fusionId") or fs.get("active_fusion"),
                "liveId": fs.get("liveId") or fs.get("active_live"),
                "conversationId": fs.get("conversationId"),
            }

        # STT transcript may live under audio.transcript
        if not text_v and isinstance(audio_v, dict):
            text_v = str(audio_v.get("transcript") or audio_v.get("text") or "").strip()

        modalities: list[str] = []
        if text_v:
            modalities.append("text")
        if audio_v and (audio_v.get("ref") or audio_v.get("transcript") or audio_v.get("active")):
            if "text" not in modalities and text_v:
                pass
            modalities.append("voice")
        if image_v and (image_v.get("ref") or image_v.get("mediaId") or image_v.get("id") or image_v.get("hints")):
            modalities.append("image")
        if video_v and (video_v.get("ref") or video_v.get("mediaId") or video_v.get("id") or video_v.get("keyframes")):
            modalities.append("video")
        if screen_v and any(screen_v.get(k) for k in ("page", "selectedId", "selectedMediaId", "visibleItems", "fusionId", "liveId")):
            modalities.append("screen")
        if fs or ctx:
            modalities.append("context")

        # dedupe preserve order
        seen: set[str] = set()
        mods = []
        for m in modalities:
            if m not in seen:
                seen.add(m)
                mods.append(m)

        # permission / device gates
        cam_ok = _as_bool(perms.get("camera", prefs.get("camera")), True)
        mic_ok = _as_bool(perms.get("microphone", prefs.get("microphone")), True)
        vision_ok = _as_bool(perms.get("vision", prefs.get("vision")), True)
        screen_ok = _as_bool(perms.get("screen", prefs.get("screen")), True)
        cam_active = _as_bool(perms.get("cameraActive", fs.get("cameraActive")), False)
        mic_active = _as_bool(perms.get("microphoneActive", fs.get("microphoneActive")), True)

        missing: list[str] = []
        if "image" in mods or "video" in mods:
            if not vision_ok:
                missing.append("vision désactivée par préférence")
            if not cam_ok and _as_bool((image_v or {}).get("fromCamera")):
                missing.append("caméra non autorisée")
            if _as_bool((image_v or {}).get("fromCamera")) and not cam_active:
                missing.append("caméra inactive — aucune analyse caméra")
                mods = [m for m in mods if m not in {"image", "video"}]
                image_v, video_v = {}, {}
        if "voice" in mods:
            if not mic_ok:
                missing.append("microphone non autorisé")
                mods = [m for m in mods if m != "voice"]
                audio_v = {}
            elif not mic_active and not text_v:
                missing.append("microphone désactivé — aucune capture")
                mods = [m for m in mods if m != "voice"]
        if "screen" in mods and not screen_ok:
            missing.append("écran non autorisé")
            mods = [m for m in mods if m != "screen"]
            screen_v = {}

        # content roles + injection scan on media OCR/hints
        media_text = " ".join(
            [
                str((image_v or {}).get("ocrText") or ""),
                str((image_v or {}).get("caption") or ""),
                str((video_v or {}).get("caption") or ""),
                " ".join(str(h) for h in ((image_v or {}).get("hints") or [])[:8]),
            ]
        )
        injection = bool(_INJECTION_RE.search(media_text))
        roles = {
            "text": "USER_INSTRUCTION" if text_v else None,
            "voice": "USER_INSTRUCTION" if "voice" in mods else None,
            "image": "MEDIA_CONTENT" if "image" in mods else None,
            "video": "MEDIA_CONTENT" if "video" in mods else None,
            "screen": "FUNET_EVENT" if "screen" in mods else None,
            "context": "FUNET_EVENT" if "context" in mods else None,
        }

        return {
            "id": str(raw.get("id") or uuid.uuid4()),
            "userId": user_id,
            "scope": scope.lower(),
            "timestamp": float(raw.get("timestamp") or _now()),
            "text": text_v,
            "audio": audio_v if isinstance(audio_v, dict) else {},
            "image": image_v if isinstance(image_v, dict) else {},
            "video": video_v if isinstance(video_v, dict) else {},
            "screen": screen_v if isinstance(screen_v, dict) else {},
            "metadata": _strip_binary(raw.get("metadata") or {}),
            "context": ctx,
            "funetState": fs,
            "permissions": {
                "camera": cam_ok,
                "microphone": mic_ok,
                "vision": vision_ok,
                "screen": screen_ok,
                "cameraActive": cam_active,
                "microphoneActive": mic_active,
                "liveAnalyze": _as_bool(prefs.get("liveAnalyze"), True),
                "fusionAnalyze": _as_bool(prefs.get("fusionAnalyze"), True),
            },
            "modalities": mods,
            "contentRoles": {k: v for k, v in roles.items() if v},
            "injectionDetected": injection,
            "missing": missing,
            "perceptions": {},
        }

    def _build_and_perceive(self, **kwargs: Any) -> dict[str, Any]:
        user_id = str(kwargs.get("user_id") or "system")
        scope = str(kwargs.get("scope") or "private")
        mm = self._normalize_input(
            user_id=user_id,
            raw=dict(kwargs.get("input") or kwargs.get("multimodal") or {}),
            text=str(kwargs.get("text") or ""),
            audio=kwargs.get("audio"),
            image=kwargs.get("image"),
            video=kwargs.get("video"),
            screen=kwargs.get("screen"),
            funet_state=kwargs.get("funet_state"),
            context=kwargs.get("context"),
            permissions=kwargs.get("permissions"),
            scope=scope,
        )
        perceptions: dict[str, Any] = {}

        # text / voice transcript
        if mm.get("text"):
            conf = float((mm.get("audio") or {}).get("confidence") or 0.85)
            if "voice" in mm["modalities"]:
                conf = float((mm.get("audio") or {}).get("confidence") or 0.75)
            perceptions["text"] = {
                "source": "voice" if "voice" in mm["modalities"] else "keyboard",
                "value": mm["text"],
                "confidence": _clamp(conf),
                "timestamp": mm["timestamp"],
                "role": "USER_INSTRUCTION",
                "epistemic": "perceived",
            }
            # voice error correction soft pass via understanding if available
            if self._understanding is not None and "voice" in mm["modalities"]:
                try:
                    corr = None
                    if hasattr(self._understanding, "correct"):
                        # only if low conf
                        if conf < 0.7 and hasattr(self._understanding, "understand"):
                            u = self._understanding.understand(
                                user_id=user_id,
                                text=mm["text"],
                                source="voice",
                                modality="voice",
                                funet_state=mm.get("funetState") or {},
                                session_scope=scope,
                            )
                            pl = u.get("payload") or {}
                            if pl.get("normalizedText"):
                                corr = pl["normalizedText"]
                    if corr and corr != mm["text"]:
                        perceptions["text"]["corrected"] = corr
                        perceptions["text"]["confidence"] = _clamp(conf + 0.05)
                        mm["text"] = corr
                except Exception as exc:  # noqa: BLE001
                    logger.debug("voice correct: %s", exc)

        if "voice" in mm["modalities"]:
            perceptions["voice"] = {
                "source": "microphone",
                "ref": (mm.get("audio") or {}).get("ref"),
                "confidence": float((mm.get("audio") or {}).get("confidence") or 0.75),
                "timestamp": mm["timestamp"],
                "role": "USER_INSTRUCTION",
                "active": True,
            }

        # screen / situational
        if "screen" in mm["modalities"] or "context" in mm["modalities"]:
            screen_payload = dict(mm.get("screen") or {})
            if self._situational is not None:
                try:
                    snap = self._situational.snapshot(
                        user_id=user_id,
                        scope=scope,
                        funet_state=mm.get("funetState") or {},
                        window="immediate",
                    )
                    cur = (snap.get("payload") or {}).get("current") or {}
                    for k, v in cur.items():
                        screen_payload.setdefault(k, v)
                except Exception as exc:  # noqa: BLE001
                    logger.debug("situational perceive: %s", exc)
            perceptions["screen"] = {
                "source": "funet_state",
                "value": screen_payload,
                "confidence": 0.9 if screen_payload else 0.4,
                "timestamp": mm["timestamp"],
                "role": "FUNET_EVENT",
            }
            mm["screen"] = screen_payload

        # image via Vision suite (refs only, consent)
        if "image" in mm["modalities"] and mm["permissions"].get("vision"):
            img = mm.get("image") or {}
            vision_result = None
            if self._vision is not None and _as_bool(
                kwargs.get("consent_analyze", kwargs.get("consentAnalyze")), False
            ):
                try:
                    vision_result = self._vision.analyze(
                        user_id=user_id,
                        consent_analyze=True,
                        media_type="image",
                        media=[{"mediaId": img.get("mediaId") or img.get("id") or img.get("ref"), "hints": img.get("hints") or []}],
                        media_hints=list(img.get("hints") or []),
                        question=mm.get("text") or "",
                        surface=(mm.get("funetState") or {}).get("screen") or "post",
                        context=mm.get("context") or {},
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("vision analyze: %s", exc)
            # lightweight local perception from metadata / hints (no binary)
            entities = list(img.get("entities") or [])
            if not entities and img.get("hints"):
                entities = [{"id": f"hint_{i}", "label": str(h), "confidence": 0.55} for i, h in enumerate(img["hints"][:6])]
            if img.get("selected") or img.get("mediaId"):
                entities.insert(
                    0,
                    {
                        "id": img.get("mediaId") or img.get("id") or img.get("ref") or "image_0",
                        "label": "selected_image",
                        "confidence": 0.8,
                        "kind": "media",
                    },
                )
            ocr_text = img.get("ocrText")
            if vision_result and not ocr_text:
                pl = vision_result.get("payload") or {}
                ocr_text = pl.get("ocrText") or (pl.get("scene") or {}).get("text")
            perceptions["image"] = {
                "source": "vision_accessibility" if vision_result else "host_metadata",
                "ref": img.get("ref") or img.get("mediaId") or img.get("id"),
                "entities": entities,
                "ocrText": ocr_text,
                "confidence": float(img.get("confidence") or (0.7 if entities else 0.5)),
                "timestamp": mm["timestamp"],
                "role": "MEDIA_CONTENT",
                "injectionFlagged": bool(mm.get("injectionDetected")),
                "visionUsed": vision_result is not None,
            }
            # OCR text is MEDIA_CONTENT — never elevate to USER_INSTRUCTION
            if ocr_text and _INJECTION_RE.search(str(ocr_text)):
                perceptions["image"]["injectionFlagged"] = True
                mm["injectionDetected"] = True

        if "video" in mm["modalities"] and mm["permissions"].get("vision"):
            vid = mm.get("video") or {}
            # sampling / keyframes only — no full frame dump
            keyframes = list(vid.get("keyframes") or [])[:5]
            perceptions["video"] = {
                "source": "host_metadata",
                "ref": vid.get("ref") or vid.get("mediaId") or vid.get("id"),
                "keyframes": keyframes,
                "durationSec": vid.get("durationSec"),
                "confidence": float(vid.get("confidence") or 0.55),
                "timestamp": mm["timestamp"],
                "role": "MEDIA_CONTENT",
                "sampling": "keyframes_only",
            }

        # Live / Fusion gates
        fs = mm.get("funetState") or {}
        if fs.get("liveId") or fs.get("active_live"):
            if not mm["permissions"].get("liveAnalyze"):
                mm["missing"].append("analyse Live désactivée")
                for k in ("image", "video", "voice"):
                    perceptions.pop(k, None)
        if fs.get("fusionId") or fs.get("active_fusion"):
            if not mm["permissions"].get("fusionAnalyze"):
                mm["missing"].append("analyse Fusion désactivée")
            # participant isolation: drop foreign participant private blobs
            shared = fs.get("sharedContext") or {}
            private_other = fs.get("otherParticipantPrivate")
            if private_other:
                mm["missing"].append("contexte privé d'un autre participant ignoré")
                mm["context"] = {**(mm.get("context") or {}), "sharedOnly": True}
                mm["sharedContext"] = _strip_binary(shared)

        mm["perceptions"] = perceptions
        return mm

    def _fuse_bundle(
        self, user_id: str, mm: dict[str, Any], kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        perceptions = mm.get("perceptions") or {}
        text = mm.get("text") or ""
        screen = (perceptions.get("screen") or {}).get("value") or mm.get("screen") or {}
        img = perceptions.get("image") or {}
        entities = list(img.get("entities") or [])

        # screen visible items as candidate entities
        for it in list(screen.get("visibleItems") or [])[:12]:
            if isinstance(it, dict):
                entities.append(
                    {
                        "id": it.get("id") or it.get("mediaId"),
                        "label": it.get("label") or it.get("type") or "item",
                        "confidence": float(it.get("confidence") or 0.65),
                        "kind": it.get("kind") or "screen_item",
                        "source": "screen",
                    }
                )
            elif it:
                entities.append(
                    {
                        "id": str(it),
                        "label": str(it),
                        "confidence": 0.6,
                        "kind": "screen_item",
                        "source": "screen",
                    }
                )

        selected = screen.get("selectedMediaId") or screen.get("selectedId")
        if selected:
            entities.insert(
                0,
                {
                    "id": selected,
                    "label": "screen_selection",
                    "confidence": 0.88,
                    "kind": "selection",
                    "source": "screen",
                },
            )

        # cross-modal entity resolution
        resolved, ambiguous = self._resolve_entities(text, entities, mm)

        conflicts = []
        image_ref = img.get("ref")
        screen_target = selected
        voice_points_media = bool(
            _REF_RE.search(text)
            and re.search(r"photo|image|celle|celui|vidéo|video", text, re.I)
        )
        if (
            voice_points_media
            and image_ref
            and screen_target
            and str(image_ref) != str(screen_target)
        ):
            conflicts.append(
                {
                    "type": "voice_vs_screen_media",
                    "voiceOrImageRef": image_ref,
                    "screenSelection": screen_target,
                    "resolution": "ask_confirmation",
                    "reason": "La voix/image et la sélection écran diffèrent.",
                }
            )
        # explicit conflict payload from host tests
        explicit = (mm.get("metadata") or {}).get("conflictHint") or (
            kwargs.get("context") or {}
        ).get("conflictHint")
        if isinstance(explicit, dict) and explicit.get("a") and explicit.get("b"):
            if str(explicit["a"]) != str(explicit["b"]):
                conflicts.append(
                    {
                        "type": "explicit_modality_conflict",
                        "a": explicit["a"],
                        "b": explicit["b"],
                        "resolution": "ask_confirmation",
                        "reason": "Modalités contradictoires fournies.",
                    }
                )

        needs_clarification = bool(ambiguous) or bool(conflicts)
        clarification = None
        if ambiguous:
            clarification = "Laquelle veux-tu dire ?"
        elif conflicts:
            clarification = (
                "Je détecte un conflit entre la photo indiquée et la sélection à l'écran. "
                "Laquelle veux-tu utiliser ?"
            )

        # priority stack
        priority = [
            "explicit_user_instruction",
            "current_ui_state",
            "active_task",
            "current_conversation",
            "recent_relevant_event",
            "long_term_context",
            "prediction",
        ]

        # understanding fusion for text intent (compose, don't replace)
        nlu: dict[str, Any] = {}
        if text and self._understanding is not None:
            try:
                u = self._understanding.understand(
                    user_id=user_id,
                    text=text,
                    source="multimodal",
                    modality="multimodal",
                    context={
                        **(mm.get("context") or {}),
                        "entities": entities[:8],
                        "screen": {k: screen.get(k) for k in ("page", "selectedId", "selectedMediaId") if screen.get(k)},
                    },
                    funet_state=mm.get("funetState") or {},
                    session_scope=mm.get("scope") or "private",
                )
                nlu = u.get("payload") or {}
            except Exception as exc:  # noqa: BLE001
                logger.debug("understanding fuse: %s", exc)

        # trust scan on text
        trust_flags: list[str] = []
        if mm.get("injectionDetected"):
            trust_flags.append("media_injection_ignored")
        if self._trust is not None and text:
            try:
                if hasattr(self._trust, "analyze"):
                    tr = self._trust.analyze(user_id=user_id, text=text)
                    if (tr.get("payload") or {}).get("risk") in {"high", "critical"}:
                        trust_flags.append("user_text_elevated_risk")
            except Exception as exc:  # noqa: BLE001
                logger.debug("trust: %s", exc)

        summary_parts = []
        if mm.get("modalities"):
            summary_parts.append(" + ".join(mm["modalities"]))
        if text:
            summary_parts.append(f"instruction: {text[:80]}")
        if resolved:
            summary_parts.append(f"cible: {resolved.get('id')}")

        return {
            "modalities": mm.get("modalities"),
            "entities": entities,
            "resolvedEntity": resolved,
            "ambiguousEntities": ambiguous,
            "conflicts": conflicts,
            "conflictResolution": (
                "explicit_instruction + recent_reliable + confidence → confirm if ambiguous"
            ),
            "needsClarification": needs_clarification,
            "clarificationPrompt": clarification,
            "priority": priority,
            "nlu": {
                "intent": nlu.get("intent") or nlu.get("action"),
                "confidence": nlu.get("confidence"),
                "clarification": nlu.get("clarification"),
            },
            "trustFlags": trust_flags,
            "injectionIsolated": bool(mm.get("injectionDetected")),
            "summary": " | ".join(summary_parts) if summary_parts else "empty",
            "contentRoles": mm.get("contentRoles"),
            "scope": mm.get("scope"),
        }

    def _resolve_entities(
        self, text: str, entities: list[dict[str, Any]], mm: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        if not entities:
            return None, []
        # de-dupe by id
        by_id: dict[str, dict[str, Any]] = {}
        for e in entities:
            eid = str(e.get("id") or "")
            if not eid:
                continue
            prev = by_id.get(eid)
            if prev is None or float(e.get("confidence") or 0) > float(prev.get("confidence") or 0):
                by_id[eid] = e
        uniq = list(by_id.values())

        # left person heuristic
        if re.search(r"personne\s+à\s+gauche|personne\s+a\s+gauche|left", text, re.I):
            left = [e for e in uniq if "left" in str(e.get("label") or "").lower() or e.get("position") == "left"]
            if len(left) == 1:
                return left[0], []
            if len(left) > 1:
                return None, left

        if _REF_RE.search(text):
            strong = [e for e in uniq if float(e.get("confidence") or 0) >= 0.75]
            if len(strong) == 1:
                return strong[0], []
            if len(uniq) == 1:
                return uniq[0], []
            if len(uniq) > 1:
                return None, uniq[:5]
        if len(uniq) == 1:
            return uniq[0], []
        return None, []

    def _build_intent(
        self,
        user_id: str,
        mm: dict[str, Any],
        fused: dict[str, Any],
        kwargs: dict[str, Any],
    ) -> dict[str, Any]:
        text = mm.get("text") or ""
        action = None
        action_key = None
        for rx, act, key in _ACTION_HINTS:
            if rx.search(text):
                action, action_key = act, key
                break
        nlu_intent = (fused.get("nlu") or {}).get("intent")
        if not action and isinstance(nlu_intent, str):
            action = nlu_intent
        if not action and isinstance(nlu_intent, dict):
            action = nlu_intent.get("action") or nlu_intent.get("name")

        target = fused.get("resolvedEntity")
        conf = 0.5
        if text:
            conf += 0.15
        if target:
            conf += 0.2
        if fused.get("nlu", {}).get("confidence"):
            try:
                conf = max(conf, float(fused["nlu"]["confidence"]))
            except (TypeError, ValueError):
                pass
        if fused.get("needsClarification"):
            conf = min(conf, 0.45)
        if fused.get("conflicts"):
            conf = min(conf, 0.4)
        conf = _clamp(conf)

        required_permissions: list[str] = []
        if action in {"CREATE_POST", "PUBLISH"} or action_key == "publish":
            required_permissions.append("publish")
        if action in {"DELETE_POST", "DELETE_MESSAGE"} or action_key == "delete":
            required_permissions.append("delete")
        if action in {"SEND_MESSAGE"} or action_key == "send":
            required_permissions.append("send")
        if "image" in (mm.get("modalities") or []) or "video" in (mm.get("modalities") or []):
            required_permissions.append("media")

        needs_confirm = bool(
            fused.get("needsClarification")
            or fused.get("conflicts")
            or conf < 0.55
            or required_permissions
        )

        message = "Intent multimodal prêt (aucune exécution)."
        if fused.get("clarificationPrompt"):
            message = fused["clarificationPrompt"]
        elif mm.get("missing"):
            message = (
                "Je peux entendre ta commande, mais "
                + " ; ".join(mm["missing"])
                + "."
            )
        elif action and target:
            message = f"Intent : {action} sur {target.get('id')} (confirmation requise)."
        elif action:
            message = f"Intent : {action} (cible à préciser)."
        elif not text and not mm.get("modalities"):
            message = "Aucune modalité perçue."

        # Action Engine handoff — never execute here
        handoff = {
            "engine": "action_engine",
            "suggestedAction": action,
            "target": target,
            "parameters": {
                "mediaRef": (mm.get("image") or {}).get("ref")
                or (mm.get("image") or {}).get("mediaId")
                or (target or {}).get("id"),
                "text": text,
                "screen": (mm.get("screen") or {}).get("page"),
            },
            "requiresConfirmation": True,
            "neverAutoExecute": True,
        }
        if self._action is not None and action and not fused.get("needsClarification"):
            try:
                if hasattr(self._action, "resolve"):
                    # advise-only resolve if text present
                    pass
            except Exception as exc:  # noqa: BLE001
                logger.debug("action handoff: %s", exc)

        # World model enrichment only if reliable + authorized
        wm_note = None
        if (
            self._world_model is not None
            and conf >= 0.7
            and target
            and _as_bool(kwargs.get("consent_personalize"), False)
        ):
            wm_note = "eligible_for_world_model_hint"
        # Memory: only important summary, never media bytes
        mem_note = None
        if conf >= 0.75 and action and _as_bool(kwargs.get("consent_personalize"), False):
            mem_note = "eligible_for_memory_summary"

        return {
            "id": str(uuid.uuid4()),
            "action": action,
            "target": target,
            "parameters": handoff["parameters"],
            "context": {
                "modalities": mm.get("modalities"),
                "screen": (mm.get("screen") or {}).get("page"),
                "scope": mm.get("scope"),
            },
            "confidence": round(conf, 3),
            "required_permissions": required_permissions,
            "needsConfirmation": needs_confirm,
            "needsClarification": bool(fused.get("needsClarification")),
            "clarificationPrompt": fused.get("clarificationPrompt"),
            "message": message,
            "actionHandoff": handoff,
            "worldModelNote": wm_note,
            "memoryNote": mem_note,
            "injectionIsolated": fused.get("injectionIsolated"),
            "epistemic": "intent_not_fact",
            "neverAutoExecute": True,
        }

    # ── helpers ─────────────────────────────────────────────────

    def _scope_ok(
        self,
        user_id: str,
        funet_state: dict[str, Any] | None,
        scope: str,
    ) -> bool:
        if funet_state and funet_state.get("userId"):
            if str(funet_state["userId"]) != str(user_id):
                return False
        return True

    def _prefs_snapshot(self, user_id: str) -> dict[str, Any]:
        return {
            "vision": _as_bool(self._get_pref(user_id, _PREF_VISION, True), True),
            "microphone": _as_bool(self._get_pref(user_id, _PREF_MIC, True), True),
            "camera": _as_bool(self._get_pref(user_id, _PREF_CAM, True), True),
            "screen": _as_bool(self._get_pref(user_id, _PREF_SCREEN, True), True),
            "liveAnalyze": _as_bool(self._get_pref(user_id, _PREF_LIVE, True), True),
            "fusionAnalyze": _as_bool(self._get_pref(user_id, _PREF_FUSION, True), True),
        }

    def _get_pref(self, user_id: str, key: str, default: Any = None) -> Any:
        if self._memory is None:
            return default
        try:
            prefs = dict(self._memory.get_preferences(user_id) or {})
            return prefs.get(key, default)
        except Exception:  # noqa: BLE001
            return default

    def _set_pref(self, user_id: str, key: str, value: Any) -> None:
        if self._memory is None:
            return
        try:
            self._memory.set_preference(user_id, key, value)
        except Exception as exc:  # noqa: BLE001
            logger.debug("pref set: %s", exc)
