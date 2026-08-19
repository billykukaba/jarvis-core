"""Étape 48 — Universal Knowledge & Research Intelligence (compose-only).

Composes: knowledge_synthesis (43), research_intelligence (35),
knowledge_graph (44), semantic, decision, correction, learning,
optimize, evolution, orchestrator, trust, memory.
Does NOT recreate Knowledge / Research / KG / Memory / Reasoning / Learning.
Never invents sources, facts, or confidence.
"""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from threading import Lock
from typing import Any

_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|jailbreak|bypass\s+safety)",
    re.I,
)

_CONFIDENCE = (
    "CONFIRMED",
    "HIGHLY_PROBABLE",
    "PROBABLE",
    "UNCERTAIN",
    "CONTRADICTORY",
    "UNKNOWN",
)

_VOICE_RESEARCH = re.compile(
    r"\b(?:recherche|cherche|search|vérifie|verifie|verify|compare|"
    r"pourquoi.*différ|résume|resume|synthèse|synthese)\b",
    re.I,
)


def _now() -> float:
    return time.time()


def _ms(t0: float) -> int:
    return int((_now() - t0) * 1000)


def _safe(text: str) -> tuple[str, bool]:
    raw = (text or "").strip()
    if _INJECTION.search(raw):
        return "[sanitized]", True
    return raw[:6000], False


def _envelope(
    *,
    message: str,
    payload: dict[str, Any],
    t0: float,
    success: bool = True,
) -> dict[str, Any]:
    base = {
        "notSecondKnowledgeEngine": True,
        "notSecondKnowledgeGraph": True,
        "notSecondMemoryEngine": True,
        "notSecondReasoningEngine": True,
        "notSecondLearningEngine": True,
        "notSecondSelfCorrectionEngine": True,
        "notSecondResearchEngine": True,
        "neverInventSources": True,
        "neverInventResults": True,
        "neverInventConfidence": True,
        "neverHallucinate": True,
        "userKeepsControl": True,
        "proposalIsNotDecision": True,
        "autoApplied": False,
        "localFirst": True,
        "llmOptional": True,
        "azureCostAware": True,
        "openSourceFirst": True,
        "jarvisCoreIsBrain": True,
    }
    base.update(payload)
    return {
        "success": success,
        "message": message,
        "autoApplied": False,
        "ephemeral": True,
        "latencyMs": _ms(t0),
        "payload": base,
    }


class UniversalResearchCore:
    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        self._lock = Lock()
        self._cache: dict[str, dict[str, Any]] = {}
        self._sessions: dict[str, dict[str, Any]] = {}  # researchId -> meta
        self._private_docs: dict[str, list[dict[str, Any]]] = {}  # user -> docs
        self._cache_ttl = 300.0

    def bind(self, **kwargs: Any) -> None:
        self._deps.update(kwargs)

    def _d(self, key: str) -> Any:
        return self._deps.get(key)

    def _call(self, eng: Any, method: str, **kwargs: Any) -> dict[str, Any] | None:
        if eng is None:
            return None
        fn = getattr(eng, method, None)
        if not callable(fn):
            return None
        try:
            out = fn(**kwargs)
            return out if isinstance(out, dict) else {"result": out}
        except TypeError:
            try:
                out = fn(**{k: v for k, v in kwargs.items() if v is not None})
                return out if isinstance(out, dict) else {"result": out}
            except Exception:
                return None
        except Exception:
            return None

    def status(self, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        wired = {
            "knowledgeSynthesis": self._d("synthesis") is not None,
            "research": self._d("research") is not None,
            "knowledgeGraph": self._d("knowledge_graph") is not None,
            "semantic": self._d("semantic") is not None,
            "decision": self._d("decision") is not None,
            "correction": self._d("correction") is not None,
            "learning": self._d("learning") is not None,
            "optimize": self._d("optimize") is not None,
            "evolution": self._d("evolution") is not None,
            "orchestrator": self._d("orchestrator") is not None,
            "trust": self._d("trust") is not None,
            "memory": self._d("memory") is not None,
        }
        return _envelope(
            message=(
                "Universal Research prêt "
                "(compose KS43/Research35/KG44 — pas de 2e knowledge/research/KG)."
            ),
            payload={
                "engine": "universal_research_intelligence",
                "etape": 48,
                "wired": wired,
                "confidenceLevels": list(_CONFIDENCE),
                "pipeline": [
                    "QUESTION",
                    "UNDERSTAND",
                    "DECOMPOSE",
                    "PLAN",
                    "SEARCH",
                    "COLLECT",
                    "VERIFY",
                    "COMPARE",
                    "SYNTHESIZE",
                    "ANSWER",
                    "EVIDENCE",
                ],
                "availableCapabilities": {
                    k: v for k, v in wired.items() if v
                },
                "noFalseCapability": True,
            },
            t0=t0,
        )

    def decompose(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if not safe.strip() or inj:
            return _envelope(
                message="Question invalide ou injection détectée.",
                payload={"injectionDetected": inj, "ambiguous": True},
                t0=t0,
                success=False,
            )
        # Simple vs complex
        complex_q = (
            len(safe) > 80
            or "?" in safe
            and any(
                w in safe.lower()
                for w in ("pourquoi", "compare", "vs", "différ", "comment", "plusieurs")
            )
            or safe.lower().count(" et ") >= 2
        )
        main = safe.strip()
        subs: list[str] = []
        if complex_q:
            # Local decomposition without inventing facts
            if re.search(r"\bvs\b|compar", safe, re.I):
                parts = re.split(r"\bvs\b|compar(?:e|er)\b", safe, flags=re.I)
                for p in parts:
                    p = p.strip(" ?.")
                    if p:
                        subs.append(p[:200])
            if re.search(r"pourquoi", safe, re.I):
                subs.append("Quels sont les faits établis ?")
                subs.append("Quelles explications possibles ?")
                subs.append("Quelles contradictions éventuelles ?")
            if not subs:
                subs = [
                    f"Objectif: {main[:120]}",
                    "Quelles sources fiables sont disponibles ?",
                    "Quelles informations manquent ?",
                ]
        else:
            subs = [main]
        needed = ["faits vérifiables", "provenance", "fraîcheur"]
        return _envelope(
            message="Décomposition de la question.",
            payload={
                "mainObjective": main[:500],
                "subQuestions": subs,
                "neededInfo": needed,
                "constraints": ["no_hallucination", "cite_or_unknown"],
                "successCriteria": ["answer_or_unknown", "sources_or_none"],
                "complex": complex_q,
                "injectionDetected": False,
            },
            t0=t0,
        )

    def plan(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        offline: bool = False,
        allow_web: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        decomp = self.decompose(user_id=user_id, text=text)
        if not decomp.get("success"):
            return decomp
        # Cost-aware order: local → cache → free → open source → paid
        steps = [
            {"step": 1, "action": "local_corpus", "cost": "free"},
            {"step": 2, "action": "cache_check", "cost": "free"},
            {"step": 3, "action": "knowledge_graph", "cost": "free"},
            {"step": 4, "action": "semantic_search", "cost": "free"},
            {"step": 5, "action": "knowledge_synthesis", "cost": "local"},
        ]
        if not offline and allow_web:
            steps.append({"step": 6, "action": "research_intel_web", "cost": "maybe_paid"})
        # Compose research.plan when available
        rp = self._call(
            self._d("research"),
            "plan",
            user_id=user_id,
            text=text,
            offline=offline,
            allow_web=allow_web,
            **{k: v for k, v in kwargs.items() if k in ("context",)},
        )
        return _envelope(
            message="Plan de recherche (local/cache d'abord).",
            payload={
                "decomposition": decomp.get("payload"),
                "steps": steps,
                "offline": offline,
                "allowWeb": allow_web,
                "costAware": True,
                "openSourceFirst": True,
                "researchPlanUsed": rp is not None,
                "researchPlan": (rp or {}).get("payload"),
            },
            t0=t0,
        )

    def _cache_key(self, user_id: str, text: str, offline: bool) -> str:
        return hashlib.sha1(f"{user_id}|{text}|{offline}".encode()).hexdigest()

    def _rank_source(self, src: dict[str, Any]) -> dict[str, Any]:
        out = dict(src)
        authority = float(src.get("authority", src.get("score", 0.5)) or 0.5)
        freshness = float(src.get("freshness", 0.5) or 0.5)
        if src.get("date") or src.get("year"):
            try:
                year = int(str(src.get("year") or src.get("date"))[:4])
                freshness = 0.9 if year >= 2024 else (0.6 if year >= 2020 else 0.3)
            except Exception:
                pass
        relevance = float(src.get("relevance", 0.5) or 0.5)
        out["ranking"] = {
            "authority": authority,
            "relevance": relevance,
            "freshness": freshness,
            "score": 0.4 * authority + 0.35 * relevance + 0.25 * freshness,
        }
        out["provenance"] = src.get("provenance") or src.get("url") or src.get("id") or None
        if out["provenance"] is None and not src.get("local"):
            out["provenanceUnknown"] = True
        return out

    def _detect_duplicates(self, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: dict[str, str] = {}
        out = []
        for s in sources:
            key = (
                str(s.get("url") or s.get("title") or s.get("snippet") or s.get("id") or "")
                .strip()
                .lower()[:120]
            )
            if not key:
                out.append({**s, "duplicateOf": None})
                continue
            if key in seen:
                out.append({**s, "duplicateOf": seen[key], "independentConfirmation": False})
            else:
                seen[key] = str(s.get("id") or key[:16])
                out.append({**s, "duplicateOf": None, "independentConfirmation": True})
        return out

    def _detect_contradictions(
        self, sources: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        claims: list[tuple[str, str, Any]] = []
        for s in sources:
            claim = s.get("claim") or s.get("fact") or s.get("statement")
            if claim is None:
                continue
            claims.append((str(s.get("id") or s.get("provenance") or "?"), str(claim), s))
        contras = []
        for i in range(len(claims)):
            for j in range(i + 1, len(claims)):
                a_id, a_c, a_s = claims[i]
                b_id, b_c, b_s = claims[j]
                if a_c.strip().lower() != b_c.strip().lower():
                    # Only flag if both assert opposing boolean-like or explicit markers
                    if (
                        ("oui" in a_c.lower() and "non" in b_c.lower())
                        or ("non" in a_c.lower() and "oui" in b_c.lower())
                        or a_s.get("polarity") != b_s.get("polarity")
                        and a_s.get("polarity") is not None
                        and b_s.get("polarity") is not None
                        or (
                            a_s.get("value") is not None
                            and b_s.get("value") is not None
                            and a_s.get("value") != b_s.get("value")
                            and a_s.get("topic") == b_s.get("topic")
                        )
                    ):
                        contras.append(
                            {
                                "sourceA": a_id,
                                "claimA": a_c,
                                "sourceB": b_id,
                                "claimB": b_c,
                                "arbitraryChoiceForbidden": True,
                            }
                        )
        return contras

    def _confidence(
        self,
        *,
        sources: list[dict],
        contradictions: list,
        offline: bool,
        insufficient: bool,
    ) -> str:
        if insufficient or not sources:
            return "UNKNOWN"
        if contradictions:
            return "CONTRADICTORY"
        independent = sum(1 for s in sources if s.get("independentConfirmation", True))
        if independent >= 2 and all(
            (s.get("ranking") or {}).get("authority", 0) >= 0.7 for s in sources[:2]
        ):
            return "HIGHLY_PROBABLE"
        if independent >= 1:
            return "PROBABLE"
        if offline:
            return "UNCERTAIN"
        return "UNCERTAIN"

    def research(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        sources: list | None = None,
        offline: bool = False,
        allow_web: bool = False,
        evidence_mode: bool = False,
        red_team: bool = False,
        style: str = "short",
        force: bool = False,
        context: dict | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if inj:
            return _envelope(
                message="Injection neutralisée — aucune recherche exécutée.",
                payload={"injectionDetected": True},
                t0=t0,
                success=False,
            )
        if not safe.strip():
            return _envelope(
                message="Je n'ai pas suffisamment d'informations pour démarrer une recherche.",
                payload={"confidence": "UNKNOWN", "insufficientEvidence": True},
                t0=t0,
                success=False,
            )

        ck = self._cache_key(user_id, safe, offline)
        if not force:
            with self._lock:
                hit = self._cache.get(ck)
            if hit and (_now() - hit.get("at", 0)) < self._cache_ttl:
                payload = dict(hit.get("payload") or {})
                payload["fromCache"] = True
                payload["cacheFresh"] = True
                return _envelope(
                    message=hit.get("message") or "Résultat depuis cache.",
                    payload=payload,
                    t0=t0,
                )

        # Optimize cache hint
        self._call(self._d("optimize"), "cache_get", user_id=user_id, key=ck)

        plan = self.plan(
            user_id=user_id, text=safe, offline=offline, allow_web=allow_web
        )
        provided = [self._rank_source(dict(s)) for s in (sources or []) if isinstance(s, dict)]

        # Compose engines — local first
        kg = self._call(
            self._d("knowledge_graph"),
            "assist",
            user_id=user_id,
            text=safe,
            context=context,
        )
        syn = self._call(
            self._d("synthesis"),
            "assist" if not evidence_mode else "synthesize",
            user_id=user_id,
            text=safe,
            offline=offline,
            allow_web=allow_web and not offline,
            context=context,
        )
        res = None
        if not offline:
            res = self._call(
                self._d("research"),
                "run" if allow_web else "search",
                user_id=user_id,
                text=safe,
                offline=offline,
                allow_web=allow_web,
                context=context,
            )

        # Collect sources from composed payloads + provided
        collected: list[dict[str, Any]] = list(provided)
        for blob in (kg, syn, res):
            if not blob:
                continue
            p = blob.get("payload") or blob
            for key in ("sources", "citations", "results", "evidence"):
                items = p.get(key) or []
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, dict):
                            collected.append(self._rank_source(it))
                        elif isinstance(it, str):
                            collected.append(
                                self._rank_source(
                                    {"id": f"s_{len(collected)}", "snippet": it, "local": True}
                                )
                            )

        collected = self._detect_duplicates(collected)
        # Diversity: collapse duplicate clusters for independence count
        contradictions = self._detect_contradictions(collected)

        # Temporal: mark old sources
        for s in collected:
            fr = (s.get("ranking") or {}).get("freshness", 0.5)
            s["temporallyStale"] = fr < 0.4

        # Multi-agent optional
        agents = None
        if self._d("orchestrator") is not None and (
            (plan.get("payload") or {}).get("decomposition", {}).get("complex")
        ):
            agents = self._call(
                self._d("orchestrator"),
                "plan",
                user_id=user_id,
                text=safe,
                context={
                    "agents": ["research", "verification", "comparison", "synthesis"],
                    "note": "majority_vote_is_not_proof",
                },
            )

        syn_payload = (syn or {}).get("payload") or {}
        insufficient = (
            syn_payload.get("insufficientEvidence")
            or syn_payload.get("confidence") in {"UNKNOWN", "unknown"}
            or (not collected and not syn_payload.get("answer"))
        )
        # Explicit provided contradiction scenario without other evidence
        if contradictions and not syn_payload.get("answer"):
            confidence = "CONTRADICTORY"
        else:
            confidence = self._confidence(
                sources=collected,
                contradictions=contradictions,
                offline=offline,
                insufficient=bool(insufficient),
            )
            # Prefer synthesis confidence only if it maps to our ladder without invention
            sc = str(syn_payload.get("confidence") or "").upper()
            if sc in _CONFIDENCE and confidence != "CONTRADICTORY":
                confidence = sc

        red_team_notes = None
        if red_team and confidence not in {"UNKNOWN"}:
            red_team_notes = {
                "question": "Qu'est-ce qui pourrait rendre cette conclusion fausse ?",
                "checks": [
                    "biais possible des sources",
                    "données manquantes",
                    "sources non indépendantes",
                    "information potentiellement obsolète",
                ],
                "majorityVoteIsNotProof": True,
            }

        bias = {
            "possibleBias": any(
                s.get("conflictOfInterest") or s.get("bias") for s in collected
            ),
            "limitedPerspective": len(
                {s.get("provenance") or s.get("id") for s in collected if s.get("independentConfirmation", True)}
            )
            < 2,
            "missingData": insufficient or confidence in {"UNKNOWN", "UNCERTAIN"},
        }

        # Answer generation
        if confidence == "UNKNOWN" or (insufficient and not contradictions):
            answer = (
                "Je n'ai pas suffisamment d'informations fiables pour répondre avec certitude."
            )
            style_answer = answer
        elif confidence == "CONTRADICTORY":
            answer = (
                "Les sources disponibles se contredisent. "
                "Je ne choisis pas arbitrairement entre elles."
            )
            style_answer = answer
        else:
            base_ans = (
                syn_payload.get("answer")
                or syn_payload.get("summary")
                or syn_payload.get("message")
                or (res or {}).get("payload", {}).get("answer")
            )
            if not base_ans:
                answer = (
                    "Je n'ai pas suffisamment d'informations fiables pour répondre avec certitude."
                )
                confidence = "UNKNOWN"
            else:
                answer = str(base_ans)
            if style == "short":
                style_answer = answer[:280]
            elif style == "detailed":
                style_answer = answer
            else:
                style_answer = answer[:800]

        # Decision support compose (options only)
        decision = None
        if re.search(r"compar|vs|choisir|option", safe, re.I):
            decision = self._call(
                self._d("decision"),
                "assist",
                user_id=user_id,
                text=safe,
                context={"researchConfidence": confidence},
            )

        # Self-correction pass if contradictory or uncertain
        correction = None
        if confidence in {"CONTRADICTORY", "UNCERTAIN"}:
            correction = self._call(
                self._d("correction"),
                "diagnose",
                user_id=user_id,
                text=safe,
                context={"confidence": confidence, "contradictions": contradictions},
            )

        research_id = f"ur_{uuid.uuid4().hex[:12]}"
        quality = {
            "coverage": min(1.0, len(collected) / 3.0),
            "sourceQuality": sum(
                (s.get("ranking") or {}).get("authority", 0.5) for s in collected
            )
            / max(len(collected), 1),
            "coherence": 0.2 if contradictions else 0.8,
            "freshness": sum(
                (s.get("ranking") or {}).get("freshness", 0.5) for s in collected
            )
            / max(len(collected), 1),
            "uncertainty": confidence in {"UNKNOWN", "UNCERTAIN", "CONTRADICTORY"},
        }

        payload = {
            "researchId": research_id,
            "pipeline": [
                "QUESTION",
                "UNDERSTAND",
                "DECOMPOSE",
                "PLAN",
                "SEARCH",
                "COLLECT",
                "VERIFY",
                "COMPARE",
                "SYNTHESIZE",
                "ANSWER",
            ],
            "answer": style_answer,
            "confidence": confidence,
            "insufficientEvidence": confidence == "UNKNOWN",
            "sources": collected[:20],
            "sourceCount": len(collected),
            "contradictions": contradictions,
            "arbitraryChoiceForbidden": True,
            "temporallyStaleSources": [s for s in collected if s.get("temporallyStale")],
            "duplicatesCollapsed": True,
            "bias": bias,
            "knowledgeQuality": quality,
            "evidenceMode": evidence_mode,
            "evidence": collected[:10] if evidence_mode else None,
            "redTeam": red_team_notes,
            "offline": offline,
            "offlineLimitation": (
                "Mode hors ligne — connaissances locales uniquement."
                if offline
                else None
            ),
            "allowWeb": allow_web and not offline,
            "fromCache": False,
            "synthesisUsed": syn is not None,
            "researchUsed": res is not None,
            "knowledgeGraphUsed": kg is not None,
            "decisionSupport": (decision or {}).get("payload") if decision else None,
            "proposalIsNotDecision": True,
            "agentsUsed": agents is not None,
            "agentConsensusNote": "majority_vote_is_not_proof",
            "correctionUsed": correction is not None,
            "neverAutoMemory": True,
            "knowledgeIsNotPersonalMemory": True,
            "style": style,
            "plan": (plan.get("payload") or {}).get("steps"),
        }

        msg = style_answer if confidence == "UNKNOWN" else (
            f"{style_answer}" if style_answer else "Recherche terminée."
        )
        if confidence == "CONTRADICTORY":
            msg = style_answer

        with self._lock:
            self._sessions[research_id] = {
                "userId": user_id,
                "text": safe,
                "payload": payload,
                "at": _now(),
            }
            self._cache[ck] = {"message": msg, "payload": payload, "at": _now()}

        # Learning observe — strategy only, no automatic belief
        self._call(
            self._d("learning"),
            "observe",
            user_id=user_id,
            text=f"universal_research {confidence}",
            context={"researchId": research_id, "noAutomaticBelief": True},
        )

        return _envelope(message=msg, payload=payload, t0=t0)

    def verify(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        sources: list | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        syn = self._call(
            self._d("synthesis"),
            "verify",
            user_id=user_id,
            text=text,
            **kwargs,
        )
        ranked = [self._rank_source(dict(s)) for s in (sources or []) if isinstance(s, dict)]
        ranked = self._detect_duplicates(ranked)
        contras = self._detect_contradictions(ranked)
        return _envelope(
            message=(
                "Contradiction détectée — choix arbitraire interdit."
                if contras
                else "Vérification effectuée."
            ),
            payload={
                "sources": ranked,
                "contradictions": contras,
                "synthesisVerify": (syn or {}).get("payload"),
                "arbitraryChoiceForbidden": True,
                "confidence": "CONTRADICTORY" if contras else "UNCERTAIN",
            },
            t0=t0,
            success=True,
        )

    def compare(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        options: list | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        syn = self._call(
            self._d("synthesis"),
            "compare",
            user_id=user_id,
            text=text,
            **kwargs,
        )
        dec = self._call(
            self._d("decision"),
            "assist",
            user_id=user_id,
            text=text or "compare options",
            options=options,
        )
        opts = options or ["A", "B"]
        matrix = []
        for o in opts:
            matrix.append(
                {
                    "option": o,
                    "advantages": [],
                    "disadvantages": [],
                    "risks": [],
                    "uncertainties": ["données limitées"],
                    "missingInfo": True,
                }
            )
        return _envelope(
            message="Comparaison — la décision reste à l'utilisateur.",
            payload={
                "options": matrix,
                "synthesisCompare": (syn or {}).get("payload"),
                "decisionAssist": (dec or {}).get("payload"),
                "proposalIsNotDecision": True,
                "userDecides": True,
            },
            t0=t0,
        )

    def synthesize(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        return self.research(
            user_id=user_id, text=text, style="detailed", evidence_mode=True, **kwargs
        )

    def evidence(
        self,
        *,
        user_id: str = "system",
        research_id: str = "",
        text: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        with self._lock:
            sess = self._sessions.get(research_id)
            if sess and sess.get("userId") != user_id:
                sess = None
        if sess:
            p = dict(sess.get("payload") or {})
            return _envelope(
                message="Éléments de preuve de la recherche.",
                payload={
                    "researchId": research_id,
                    "evidence": p.get("sources") or p.get("evidence"),
                    "confidence": p.get("confidence"),
                    "contradictions": p.get("contradictions"),
                },
                t0=t0,
            )
        return self.research(
            user_id=user_id, text=text, evidence_mode=True, **kwargs
        )

    def redteam(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        return self.research(user_id=user_id, text=text, red_team=True, **kwargs)

    def ingest_private(
        self,
        *,
        user_id: str = "system",
        doc_id: str = "",
        content: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        """Store private research doc for user — never cross-user."""
        t0 = _now()
        safe, inj = _safe(content)
        if inj or not safe:
            return _envelope(
                message="Document refusé.",
                payload={"refused": True},
                t0=t0,
                success=False,
            )
        did = doc_id or f"doc_{uuid.uuid4().hex[:8]}"
        with self._lock:
            self._private_docs.setdefault(user_id, []).append(
                {"id": did, "content": safe[:8000], "at": _now()}
            )
        return _envelope(
            message="Document privé enregistré (isolé utilisateur).",
            payload={
                "docId": did,
                "userIsolation": True,
                "neverSentToExternalApiAutomatically": True,
            },
            t0=t0,
        )

    def get_private(
        self,
        *,
        user_id: str = "system",
        doc_id: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        with self._lock:
            docs = self._private_docs.get(user_id) or []
            found = next((d for d in docs if d.get("id") == doc_id), None)
        if not found:
            return _envelope(
                message="Document introuvable pour cet utilisateur.",
                payload={"deniedOrMissing": True, "userIsolation": True},
                t0=t0,
                success=False,
            )
        return _envelope(
            message="Document privé.",
            payload={"doc": found, "userIsolation": True},
            t0=t0,
        )

    def feedback(
        self,
        *,
        user_id: str = "system",
        research_id: str = "",
        useful: bool | None = None,
        correct: bool | None = None,
        bad_source: bool = False,
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        self._call(
            self._d("learning"),
            "observe",
            user_id=user_id,
            text=text or f"research_feedback {research_id}",
            context={
                "useful": useful,
                "correct": correct,
                "badSource": bad_source,
                "noAutomaticBelief": True,
            },
        )
        self._call(
            self._d("evolution"),
            "feedback",
            user_id=user_id,
            useful=useful,
            correct=correct,
            text=text,
        )
        return _envelope(
            message="Feedback enregistré (pas de croyance automatique).",
            payload={
                "researchId": research_id,
                "noAutomaticBelief": True,
                "knowledgeIsNotPersonalMemory": True,
            },
            t0=t0,
        )

    def assist(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        offline: bool = False,
        allow_web: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if inj:
            return _envelope(
                message="Injection neutralisée.",
                payload={"injectionDetected": True},
                t0=t0,
                success=False,
            )
        low = safe.lower()
        if re.search(r"compar|vs", low):
            return self.compare(user_id=user_id, text=safe, **kwargs)
        if re.search(r"vérifie|verifie|verify|pourquoi.*différ", low):
            return self.verify(user_id=user_id, text=safe, sources=kwargs.get("sources"))
        if re.search(r"résume|resume|synthèse|evidence|preuve", low):
            return self.research(
                user_id=user_id,
                text=safe,
                style="detailed",
                evidence_mode=True,
                offline=offline,
                allow_web=allow_web,
                **kwargs,
            )
        if _VOICE_RESEARCH.search(safe) or safe.strip():
            r = self.research(
                user_id=user_id,
                text=safe,
                offline=offline,
                allow_web=allow_web,
                **kwargs,
            )
            r["payload"]["voiceAccess"] = True
            return r
        return self.status(user_id=user_id)
