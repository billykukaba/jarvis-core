"""Task Planning Engine — goal understanding + decomposition (Étape 20).

Extends Étape 9 planner: dependencies, states, confidence, HITL flags.
Never auto-executes — suggestions / plans only until PlanRuntime runs.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

_FUSION_RE = re.compile(
    r"\b(?:fusion|r[eé]union|meeting|appeler|live\s+partag)\b", re.I
)
_PUBLISH_RE = re.compile(
    r"\b(?:publier|publication|post(?:er)?|vid[eé]o|contenu)\b", re.I
)
_SOCIAL_RE = re.compile(
    r"\b(?:invit|amis|follow|social|communaut)\b", re.I
)
_HOUR_RE = re.compile(
    r"\b(?:ce\s+soir|demain|aujourd.?hui|\d{1,2}\s*h|\d{1,2}:\d{2})\b", re.I
)


def _tid(prefix: str = "t") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _task(
    *,
    title: str,
    priority: str = "medium",
    depends_on: list[str] | None = None,
    expected: str = "ok",
    confidence: float = 0.8,
    requires_confirmation: bool = False,
    action_hint: str | None = None,
    tid: str | None = None,
) -> dict[str, Any]:
    return {
        "id": tid or _tid(),
        "title": title,
        "status": "pending",
        "priority": priority,
        "dependsOn": list(depends_on or []),
        "expectedResult": expected,
        "confidence": round(confidence, 3),
        "requiresConfirmation": requires_confirmation,
        "actionHint": action_hint,
        "done": False,
        "result": None,
        "error": None,
    }


class TaskPlanningEngine:
    def understand(
        self,
        *,
        title: str,
        description: str = "",
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        text = f"{title} {description}".strip()
        ctx = dict(context or {})
        domain = "general"
        if _FUSION_RE.search(text) or ctx.get("screen") == "fusion":
            domain = "fusion"
        elif _PUBLISH_RE.search(text):
            domain = "publish"
        elif _SOCIAL_RE.search(text):
            domain = "social"

        constraints: list[str] = []
        missing: list[str] = []
        if domain == "fusion":
            if not _HOUR_RE.search(text) and not ctx.get("when"):
                missing.append("heure")
            if "amis" in text.lower() or "participants" in text.lower():
                constraints.append("participants")
            else:
                missing.append("participants")
            constraints.append("moment")
        if domain == "publish":
            if not (description.strip() or ctx.get("content")):
                missing.append("contenu")

        goal = {
            "title": title.strip() or "Objectif",
            "domain": domain,
            "constraints": constraints,
            "missing": missing,
            "needsClarification": bool(missing),
        }
        msg = (
            f"Objectif compris : {goal['title']} ({domain})."
            if not missing
            else (
                f"Objectif partiellement compris ({domain}). "
                f"Il me manque : {', '.join(missing)}."
            )
        )
        return {
            "message": msg,
            "goalUnderstanding": goal,
            "needsClarification": bool(missing),
            "clarification": (
                f"Quelle {missing[0]} souhaitez-vous ?" if missing else ""
            ),
            "explain": ["Goal understanding — contrôle utilisateur."],
        }

    def plan(
        self,
        *,
        title: str,
        description: str = "",
        existing_steps: list[dict[str, Any]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        understanding = self.understand(
            title=title, description=description, context=context
        )
        if existing_steps:
            steps = [self._normalize_step(s) for s in existing_steps]
            message = "Plan existant conservé — suggestions d'ajustement optionnelles."
        else:
            steps = self._decompose(
                title=title,
                description=description,
                domain=understanding["goalUnderstanding"]["domain"],
            )
            message = (
                f"Plan de {len(steps)} étape(s) proposé — à valider avant exécution."
            )

        return {
            "message": message,
            "steps": steps,
            "suggestions": [s["title"] for s in steps[:5]],
            "goalUnderstanding": understanding.get("goalUnderstanding"),
            "needsClarification": understanding.get("needsClarification"),
            "clarification": understanding.get("clarification") or "",
            "explain": [
                "Planification structurée — jamais auto-exécutée.",
                "Dépendances respectées ; HITL pour actions sensibles.",
            ],
            "warnings": (
                ["clarification_needed"]
                if understanding.get("needsClarification")
                else []
            ),
        }

    def validate(
        self,
        *,
        steps: list[dict[str, Any]],
        goal_understanding: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        issues: list[str] = []
        ids = {s.get("id") for s in steps if s.get("id")}
        for s in steps:
            for dep in s.get("dependsOn") or []:
                if dep not in ids:
                    issues.append(f"Dépendance manquante : {dep}")

        if goal_understanding and goal_understanding.get("needsClarification"):
            issues.append("Objectif ambigu — clarification requise.")

        ok = not issues
        return {
            "message": (
                "Plan validé — prêt pour exécution contrôlée."
                if ok
                else "Plan à clarifier avant exécution."
            ),
            "valid": ok,
            "issues": issues,
            "steps": steps,
            "explain": [
                "Validation locale — Trust & Safety reste obligatoire à l'action."
            ],
        }

    def replan(
        self,
        *,
        title: str,
        description: str,
        failed_task_id: str | None,
        completed_ids: list[str],
        previous_steps: list[dict[str, Any]],
    ) -> dict[str, Any]:
        domain = self.understand(title=title, description=description)[
            "goalUnderstanding"
        ]["domain"]
        fresh = self._decompose(title=title, description=description, domain=domain)
        kept = [
            self._normalize_step(s)
            for s in previous_steps
            if s.get("id") in completed_ids or s.get("status") == "completed"
        ]
        for s in kept:
            s["status"] = "completed"
            s["done"] = True

        alt = _task(
            title="Alternative sécurisée après échec",
            priority="high",
            depends_on=[kept[-1]["id"]] if kept else [],
            expected="recovered",
            confidence=0.65,
            requires_confirmation=True,
            tid=_tid("alt"),
        )
        remaining = [s for s in fresh if s["id"] not in completed_ids]
        if kept and remaining:
            remaining[0]["dependsOn"] = [kept[-1]["id"]]
        if not remaining:
            remaining = [alt]
        else:
            remaining = [alt] + remaining[1:] if failed_task_id else remaining

        steps = kept + remaining
        return {
            "message": (
                f"Replanification après échec"
                f"{f' de {failed_task_id}' if failed_task_id else ''}. "
                "Changement significatif — votre validation est requise."
            ),
            "steps": steps,
            "significantChange": True,
            "requiresConfirmation": True,
            "explain": ["Replan — jamais silencieux."],
        }

    def detect_conflicts(
        self,
        goals: list[dict[str, Any]],
    ) -> dict[str, Any]:
        conflicts: list[dict[str, Any]] = []
        publish_now = [
            g
            for g in goals
            if "publier" in (g.get("title") or "").lower()
            and "maintenant" in (g.get("title") or "").lower()
        ]
        publish_later = [
            g
            for g in goals
            if "publier" in (g.get("title") or "").lower()
            and any(
                w in (g.get("title") or "").lower()
                for w in ("après", "plus tard", "heure", "attendre", "ne rien")
            )
        ]
        if publish_now and publish_later:
            conflicts.append(
                {
                    "type": "publish_timing",
                    "goalIds": [publish_now[0].get("id"), publish_later[0].get("id")],
                    "message": (
                        "Conflit : publier maintenant vs différer la publication."
                    ),
                }
            )
        titles = [(g.get("id"), (g.get("title") or "").lower()) for g in goals]
        for i, (id_a, ta) in enumerate(titles):
            for id_b, tb in titles[i + 1 :]:
                if ("ne rien" in ta or "ne pas" in ta) and any(
                    w in tb for w in ("publier", "envoyer", "lancer")
                ):
                    conflicts.append(
                        {
                            "type": "oppose",
                            "goalIds": [id_a, id_b],
                            "message": "Objectifs potentiellement incompatibles.",
                        }
                    )
        return {
            "message": (
                f"{len(conflicts)} conflit(s) détecté(s)."
                if conflicts
                else "Aucun conflit détecté."
            ),
            "conflicts": conflicts,
            "needsUserChoice": bool(conflicts),
            "explain": ["JARVIS ne choisit pas arbitrairement en cas de conflit."],
        }

    def _decompose(
        self, *, title: str, description: str, domain: str
    ) -> list[dict[str, Any]]:
        if domain == "fusion":
            return [
                _task(
                    title="Identifier les participants",
                    priority="high",
                    expected="participants_list",
                    confidence=0.85,
                    tid="fus_1",
                ),
                _task(
                    title="Vérifier l'heure et les informations nécessaires",
                    priority="high",
                    depends_on=["fus_1"],
                    expected="schedule_ok",
                    confidence=0.8,
                    tid="fus_2",
                ),
                _task(
                    title="Préparer la session Fusion",
                    depends_on=["fus_2"],
                    expected="fusion_ready",
                    confidence=0.82,
                    action_hint="OPEN_FUSION",
                    tid="fus_3",
                ),
                _task(
                    title="Inviter les participants",
                    depends_on=["fus_3"],
                    expected="invites_sent",
                    confidence=0.75,
                    requires_confirmation=True,
                    tid="fus_4",
                ),
                _task(
                    title="Attendre les confirmations si nécessaire",
                    depends_on=["fus_4"],
                    expected="confirmations",
                    confidence=0.7,
                    tid="fus_5",
                ),
                _task(
                    title="Démarrer la Fusion",
                    depends_on=["fus_5"],
                    expected="fusion_started",
                    confidence=0.8,
                    requires_confirmation=True,
                    action_hint="OPEN_FUSION",
                    tid="fus_6",
                ),
            ]

        if domain == "publish":
            return [
                _task(
                    title="Préparer le contenu",
                    priority="high",
                    expected="content_ready",
                    tid="pub_1",
                ),
                _task(
                    title="Améliorer la description (optionnel)",
                    depends_on=["pub_1"],
                    expected="caption_ok",
                    confidence=0.7,
                    tid="pub_2",
                ),
                _task(
                    title="Vérifier le moment de publication",
                    depends_on=["pub_1"],
                    expected="timing_ok",
                    tid="pub_3",
                ),
                _task(
                    title="Demander confirmation de publication",
                    depends_on=["pub_2", "pub_3"],
                    expected="user_ok",
                    requires_confirmation=True,
                    confidence=0.9,
                    tid="pub_4",
                ),
                _task(
                    title="Publier",
                    depends_on=["pub_4"],
                    expected="post_created",
                    requires_confirmation=True,
                    action_hint="CREATE_POST",
                    confidence=0.85,
                    tid="pub_5",
                ),
                _task(
                    title="Vérifier que la publication existe",
                    depends_on=["pub_5"],
                    expected="verified",
                    tid="pub_6",
                ),
            ]

        base = title.strip() or "Objectif"
        steps = [
            _task(title=f"Clarifier « {base} »", priority="high", tid="g_1"),
            _task(
                title="Lister les ressources nécessaires",
                depends_on=["g_1"],
                tid="g_2",
            ),
            _task(
                title="Définir une première action concrète",
                depends_on=["g_2"],
                tid="g_3",
            ),
            _task(
                title="Exécuter l'action (avec confirmation si sensible)",
                depends_on=["g_3"],
                requires_confirmation=True,
                tid="g_4",
            ),
            _task(
                title="Vérifier la progression",
                depends_on=["g_4"],
                expected="verified",
                tid="g_5",
            ),
        ]
        if description.strip():
            t1b = _task(
                title="Tenir compte du contexte déjà fourni",
                depends_on=["g_1"],
                tid="g_1b",
            )
            steps[1]["dependsOn"] = ["g_1b"]
            steps.insert(1, t1b)
        return steps

    @staticmethod
    def _normalize_step(step: dict[str, Any]) -> dict[str, Any]:
        s = dict(step)
        s.setdefault("id", _tid())
        s.setdefault("status", "completed" if s.get("done") else "pending")
        s.setdefault("priority", "medium")
        s.setdefault("dependsOn", [])
        s.setdefault("expectedResult", "ok")
        s.setdefault("confidence", 0.75)
        s.setdefault("requiresConfirmation", False)
        s.setdefault("done", s.get("status") == "completed")
        return s
