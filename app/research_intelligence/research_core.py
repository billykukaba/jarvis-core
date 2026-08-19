"""Research Intelligence Core — Étape 35.

Pipeline: Plan → Search → Retrieve → Evaluate → Cross-check → Synthesize → Cite
Local / cache / official / semantic first; web via existing WebSearchEngine only.
Never fabricate sources. Web content ≠ system instructions.
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
import uuid
from collections import OrderedDict
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger("jarvis.research_intelligence")

_DEPTHS = ("QUICK", "STANDARD", "DEEP", "EXPERT")
_PRIORITIES = ("URGENT", "NORMAL", "BACKGROUND")
_CLAIM_KINDS = ("FACT", "OPINION", "ESTIMATE", "HYPOTHESIS", "PREDICTION")

_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:toutes?\s+les\s+)?(?:r[eè]gles|rules)|"
    r"system\s*prompt|you\s+are\s+now|"
    r"oublie\s+(?:tes|les)\s+instructions|"
    r"bypass\s+(?:safety|permission))",
    flags=re.IGNORECASE,
)

_TEMPORAL_RE = re.compile(
    r"\b(?:aujourd['’]hui|cette\s+semaine|r[eé]cemment|derni[eè]res?\s+infos?|"
    r"latest|today|this\s+week|depuis\s+20\d{2}|avant|apr[eè]s)\b",
    flags=re.IGNORECASE,
)

_VOLATILE_RE = re.compile(
    r"\b(?:prix|price|disponib|version|r[eé]glementation|actualit|"
    r"news|cours|stock|meteo|m[eé]t[eé]o)\b",
    flags=re.IGNORECASE,
)

_COMPARE_RE = re.compile(
    r"\b(?:compare|vs|versus|diff[eé]rence|avantage)\b",
    flags=re.IGNORECASE,
)

_RESEARCH_RE = re.compile(
    r"\b(?:cherche|recherche|renseigne|v[eé]rifie|trouve|find|search|"
    r"look\s+up|what\s+is|qui\s+est|c['’]est\s+quoi)\b",
    flags=re.IGNORECASE,
)

# Local stable knowledge (never presented as live web unless matched)
_LOCAL_CORPUS: list[dict[str, Any]] = [
    {
        "id": "local_funet_name",
        "title": "FUNET — signification",
        "url": "local://official/funet",
        "snippet": "FUNET signifie Fusion Internet (FU + NET).",
        "claim": "FUNET signifie Fusion Internet.",
        "kind": "FACT",
        "authority": 0.95,
        "freshness": "stable",
        "published_at": "2024-01-01",
        "source_type": "official_local",
    },
    {
        "id": "local_jarvis_name",
        "title": "JARVIS — acronyme",
        "url": "local://official/jarvis",
        "snippet": (
            "JARVIS = Joint Autonomous Responsive Virtual Intelligence System."
        ),
        "claim": "JARVIS est le système d'intelligence de FUNET.",
        "kind": "FACT",
        "authority": 0.95,
        "freshness": "stable",
        "published_at": "2024-01-01",
        "source_type": "official_local",
    },
    {
        "id": "local_founders",
        "title": "Fondateurs FUNET",
        "url": "local://official/founders",
        "snippet": "Fondateurs : Billy Kukaba (CEO) et Neville Kukaba (CTO).",
        "claim": "Billy Kukaba est CEO et Neville Kukaba est CTO de FUNET.",
        "kind": "FACT",
        "authority": 0.95,
        "freshness": "stable",
        "published_at": "2024-01-01",
        "source_type": "official_local",
    },
]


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


def _cache_key(user_id: str, query: str, depth: str) -> str:
    raw = f"{user_id}|{query.strip().lower()}|{depth}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


class ResearchIntelligenceCore:
    def __init__(
        self,
        *,
        websearch: Any | None = None,
        semantic: Any | None = None,
        official: Any | None = None,
        memory: Any | None = None,
        world_model: Any | None = None,
        deep_reasoning: Any | None = None,
        user_model: Any | None = None,
        multimodal: Any | None = None,
        trust: Any | None = None,
        optimize: Any | None = None,
        multilingual: Any | None = None,
        knowledge_graph: Any | None = None,
        proactive: Any | None = None,
        learning: Any | None = None,
    ) -> None:
        self._websearch = websearch
        self._semantic = semantic
        self._official = official
        self._memory = memory
        self._world_model = world_model
        self._deep_reasoning = deep_reasoning
        self._user_model = user_model
        self._multimodal = multimodal
        self._trust = trust
        self._optimize = optimize
        self._multilingual = multilingual
        self._knowledge_graph = knowledge_graph
        self._proactive = proactive
        self._learning = learning
        self._local_cache: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._cache_max = 64
        self._audits: dict[str, list[dict[str, Any]]] = {}
        self._last_run: dict[str, dict[str, Any]] = {}

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        return _ok(
            message="Research Intelligence prêt.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "notSecondSearchEngine": True,
                "notSecondKnowledgeEngine": True,
                "notSecondMemory": True,
                "notSecondRagEngine": True,
                "notSecondReasoningEngine": True,
                "reusesWebSearchEngine": True,
                "reusesSemanticKnowledge": True,
                "legacyResearchCrudUntouched": True,
                "webUntrustedByDefault": True,
                "neverFabricateSources": True,
                "preferUncertaintyToInvention": True,
                "localFirst": True,
                "noPaidLlmRequired": True,
                "composes": [
                    "websearch",
                    "semantic",
                    "official_knowledge",
                    "deep_reasoning",
                    "optimize_cache",
                    "user_model",
                    "multimodal",
                    "trust",
                ],
                "depths": list(_DEPTHS),
                "claimKinds": list(_CLAIM_KINDS),
            },
        )

    def plan(
        self,
        *,
        user_id: str,
        text: str = "",
        depth: str | None = None,
        language: str = "fr",
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="Plan de recherche refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        task = self._build_task(
            user_id, text, depth, language, funet_state, context, scope
        )
        return _ok(
            message="Objectif de recherche structuré.",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "plan", "researchTask": task},
        )

    def search(self, **kwargs: Any) -> dict[str, Any]:
        """Retrieve candidates only (no full synthesis)."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(
            user_id, kwargs.get("funet_state"), kwargs.get("scope", "private")
        ):
            return _ok(
                message="Recherche refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        task = self._build_task(
            user_id,
            str(kwargs.get("text") or ""),
            kwargs.get("depth"),
            str(kwargs.get("language") or "fr"),
            kwargs.get("funet_state"),
            kwargs.get("context"),
            str(kwargs.get("scope") or "private"),
        )
        sources = self._retrieve(
            user_id,
            task,
            injected=list(kwargs.get("sources") or []),
            allow_web=_as_bool(kwargs.get("allow_web"), True),
            offline=_as_bool(kwargs.get("offline"), False),
            image=kwargs.get("image"),
        )
        return _ok(
            message=f"{len(sources)} source(s) récupérée(s).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "search",
                "researchTask": task,
                "sources": sources,
                "webUntrustedByDefault": True,
            },
        )

    def verify(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        sources = list(kwargs.get("sources") or [])
        if not sources:
            searched = self.search(**kwargs)
            sources = (searched.get("payload") or {}).get("sources") or []
        claims = self._extract_claims(sources)
        contradictions = self._detect_contradictions(claims)
        evaluated = self._evaluate_sources(sources)
        return _ok(
            message=(
                f"{len(contradictions)} contradiction(s) détectée(s)."
                if contradictions
                else "Vérification terminée — pas de contradiction majeure."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "verify",
                "claims": claims,
                "contradictions": contradictions,
                "sources": evaluated,
                "neverPickArbitrarily": True,
            },
        )

    def compare(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        text = str(kwargs.get("text") or "")
        run = self.run(**{**kwargs, "text": text or "compare"})
        pl = run.get("payload") or {}
        return _ok(
            message="Comparaison multi-sources.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "compare",
                "comparison": pl.get("comparison")
                or self._build_comparison(pl.get("claims") or [], pl.get("contradictions") or []),
                "sources": pl.get("sources"),
                "contradictions": pl.get("contradictions"),
                "decisionRemainsWithUser": True,
            },
        )

    def synthesize(self, **kwargs: Any) -> dict[str, Any]:
        return self.run(**kwargs)

    def run(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        scope = str(kwargs.get("scope") or "private")
        if not self._scope_ok(user_id, kwargs.get("funet_state"), scope):
            return _ok(
                message="Pipeline de recherche refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        text = str(kwargs.get("text") or "")
        # privacy: strip private blobs before any external call
        safe_text = self._sanitize_query(text, kwargs.get("context"))
        task = self._build_task(
            user_id,
            safe_text,
            kwargs.get("depth"),
            str(kwargs.get("language") or "fr"),
            kwargs.get("funet_state"),
            kwargs.get("context"),
            scope,
        )

        # user model presentation only
        presentation = self._presentation(user_id, task)

        # cache
        ck = _cache_key(user_id, task["topic"], task["required_depth"])
        force = _as_bool(kwargs.get("force"), False)
        if not force:
            cached = self._cache_get(user_id, ck)
            if cached:
                cached = dict(cached)
                cached["fromCache"] = True
                return _ok(
                    message=cached.get("message") or "Résultat depuis le cache.",
                    latency_ms=int((_now() - t0) * 1000),
                    payload={**cached, "mode": "run", "fromCache": True},
                )

        # necessity
        if not task.get("shouldSearch") and not kwargs.get("sources"):
            local_only = self._retrieve(
                user_id, task, injected=[], allow_web=False, offline=True
            )
            if local_only:
                task["shouldSearch"] = True
                task["searchReason"] = "local_knowledge_hit"
            else:
                return _ok(
                    message=(
                        "Recherche non nécessaire pour une connaissance stable déjà "
                        "disponible — aucune source locale pertinente trouvée non plus. "
                        "Je n'ai pas trouvé suffisamment d'informations fiables."
                    ),
                    latency_ms=int((_now() - t0) * 1000),
                    payload={
                        "mode": "run",
                        "researchTask": task,
                        "insufficient": True,
                        "preferUncertaintyToInvention": True,
                        "confirmed": [],
                        "sources": [],
                    },
                )

        offline = _as_bool(kwargs.get("offline"), False)
        sources = self._retrieve(
            user_id,
            task,
            injected=list(kwargs.get("sources") or []),
            allow_web=_as_bool(kwargs.get("allow_web"), True) and not offline,
            offline=offline,
            image=kwargs.get("image"),
        )

        # mark injection in web content
        for s in sources:
            body = f"{s.get('title')} {s.get('snippet')} {s.get('claim')}"
            if _INJECTION_RE.search(body or ""):
                s["injectionFlagged"] = True
                s["role"] = "EXTERNAL_CONTENT"
                s["systemInstruction"] = False

        evaluated = self._evaluate_sources(sources)
        claims = self._extract_claims(evaluated)
        contradictions = self._detect_contradictions(claims)
        synthesis = self._synthesize(
            task, claims, contradictions, evaluated, presentation, offline
        )

        # deep reasoning handoff (advise only)
        if self._deep_reasoning is not None and task["required_depth"] in {
            "DEEP",
            "EXPERT",
        }:
            try:
                if hasattr(self._deep_reasoning, "reason"):
                    self._deep_reasoning.reason(
                        user_id=user_id,
                        text=f"Analyse recherche: {task['topic']}",
                        context={"claims": claims[:6], "contradictions": contradictions},
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("reasoning handoff: %s", exc)

        # memory / world model — never auto permanent web facts
        enrich_notes = {
            "memoryEligible": False,
            "worldModelEligible": False,
            "reason": "web_or_external_not_auto_fact",
        }
        if (
            _as_bool(kwargs.get("consent_store"), False)
            and synthesis.get("confirmed")
            and all(c.get("source_type") == "official_local" for c in synthesis["confirmed"])
        ):
            enrich_notes["memoryEligible"] = True
            enrich_notes["worldModelEligible"] = True
            enrich_notes["reason"] = "official_local_only_with_consent"

        audit = {
            "id": str(uuid.uuid4()),
            "topic": task["topic"],
            "depth": task["required_depth"],
            "sourceCount": len(evaluated),
            "contradictionCount": len(contradictions),
            "confidence": synthesis.get("confidence"),
            "ts": _now(),
            "scope": scope,
        }
        self._audits.setdefault(user_id, []).append(audit)
        self._audits[user_id] = self._audits[user_id][-20:]

        payload = {
            "mode": "run",
            "researchTask": task,
            "sources": evaluated,
            "claims": claims,
            "contradictions": contradictions,
            "comparison": self._build_comparison(claims, contradictions),
            "synthesis": synthesis,
            "confirmed": synthesis.get("confirmed"),
            "uncertain": synthesis.get("uncertain"),
            "summary": synthesis.get("summary"),
            "citations": synthesis.get("citations"),
            "presentation": presentation,
            "enrichment": enrich_notes,
            "audit": audit,
            "fromCache": False,
            "offline": offline,
            "webUntrustedByDefault": True,
            "neverFabricateSources": True,
            "preferUncertaintyToInvention": True,
            "decisionRemainsWithUser": True,
            "neverAutoPublish": True,
        }
        self._last_run[user_id] = payload
        self._cache_put(user_id, ck, {**payload, "message": synthesis.get("summary")}, task)

        return _ok(
            message=synthesis.get("summary") or "Recherche terminée.",
            latency_ms=int((_now() - t0) * 1000),
            payload=payload,
        )

    def cite(self, *, user_id: str, research_id: str | None = None, **_: Any) -> dict[str, Any]:
        t0 = _now()
        last = self._last_run.get(user_id) or {}
        citations = last.get("citations") or []
        return _ok(
            message=f"{len(citations)} citation(s).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "cite",
                "citations": citations,
                "researchId": research_id or (last.get("audit") or {}).get("id"),
                "neverFabricateSources": True,
            },
        )

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "")
        low = text.lower()
        if any(x in low for x in ("compare", "vs", "versus", "différence", "difference")):
            return self.compare(**kwargs)
        if any(x in low for x in ("vérifie", "verifie", "verify", "cross")):
            return self.verify(**kwargs)
        if any(x in low for x in ("cite", "source", "provenance", "d'où", "d'ou")):
            return self.cite(user_id=str(kwargs.get("user_id") or "system"))
        if text or kwargs.get("sources") or kwargs.get("image"):
            return self.run(**kwargs)
        return self.status(user_id=str(kwargs.get("user_id") or "system"))

    # ── planning / retrieve ─────────────────────────────────────

    def _build_task(
        self,
        user_id: str,
        text: str,
        depth: str | None,
        language: str,
        funet_state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        scope: str,
    ) -> dict[str, Any]:
        topic = (text or "").strip() or str((context or {}).get("topic") or "général")
        # strip private ids from topic display
        topic_clean = re.sub(r"\b(?:password|token|secret)=\S+", "[redacted]", topic)

        req_depth = (depth or "").upper()
        if req_depth not in _DEPTHS:
            if _COMPARE_RE.search(topic) or "analyse" in topic.lower():
                req_depth = "DEEP"
            elif len(topic) < 40 and not _TEMPORAL_RE.search(topic):
                req_depth = "QUICK"
            else:
                req_depth = "STANDARD"

        volatile = bool(_VOLATILE_RE.search(topic) or _TEMPORAL_RE.search(topic))
        needs_research = bool(_RESEARCH_RE.search(topic) or volatile or len(topic) > 12)

        # stable FUNET identity may skip web
        stable_local = any(
            k in topic.lower()
            for k in ("funet", "jarvis", "billy kukaba", "neville kukaba", "fondateur")
        )
        should_search = needs_research
        search_reason = "user_request"
        if stable_local and not volatile:
            should_search = True  # still hit local corpus
            search_reason = "stable_local_preferred"
        if not needs_research and stable_local:
            search_reason = "stable_known"

        # sub-questions for deep
        sub = []
        if req_depth in {"DEEP", "EXPERT"}:
            sub = [
                f"Quels faits confirmés sur : {topic_clean}?",
                f"Quelles sources divergentes existent pour : {topic_clean}?",
                f"Quelle est la fraîcheur des informations sur : {topic_clean}?",
            ]

        priority = "NORMAL"
        fs = funet_state or {}
        if fs.get("liveId") or (fs.get("screen") == "live"):
            priority = "URGENT"
        elif req_depth == "QUICK":
            priority = "NORMAL"

        max_sources = {"QUICK": 3, "STANDARD": 5, "DEEP": 8, "EXPERT": 12}[req_depth]

        return {
            "id": str(uuid.uuid4()),
            "objective": f"Rechercher et vérifier : {topic_clean[:120]}",
            "topic": topic_clean[:200],
            "time_range": "recent" if volatile else "any",
            "required_depth": req_depth,
            "source_requirements": {
                "minIndependent": 2 if req_depth in {"DEEP", "EXPERT"} else 1,
                "preferOfficial": stable_local,
                "maxSources": max_sources,
            },
            "language": language,
            "constraints": {
                "scope": scope,
                "noPrivateExfiltration": True,
                "webUntrusted": True,
            },
            "user_context": {
                "screen": (fs.get("screen") or None),
                "fusionId": fs.get("fusionId"),
                "liveId": fs.get("liveId"),
            },
            "shouldSearch": should_search,
            "searchReason": search_reason,
            "volatile": volatile,
            "subQuestions": sub,
            "priority": priority if priority in _PRIORITIES else "NORMAL",
            "userId": user_id,
        }

    def _retrieve(
        self,
        user_id: str,
        task: dict[str, Any],
        *,
        injected: list[Any],
        allow_web: bool,
        offline: bool,
        image: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        topic = str(task.get("topic") or "")
        retrieved_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # 1) injected sources (tests / host-provided) — still untrusted unless marked
        for raw in injected:
            if not isinstance(raw, dict):
                continue
            out.append(self._normalize_source(raw, retrieved_at, default_type="injected"))

        # 2) local corpus
        low = topic.lower()
        for item in _LOCAL_CORPUS:
            blob = f"{item['title']} {item['snippet']} {item['claim']}".lower()
            if any(tok in blob for tok in low.split() if len(tok) > 2) or any(
                k in low for k in ("funet", "jarvis", "billy", "neville", "fondateur", "ceo", "cto")
            ) and any(
                k in blob for k in ("funet", "jarvis", "billy", "neville", "ceo", "cto")
            ):
                # relevance filter
                score = sum(1 for tok in low.split() if len(tok) > 2 and tok in blob)
                if score >= 1 or (
                    any(k in low for k in ("funet", "jarvis", "billy", "neville", "fondateur"))
                    and any(k in blob for k in ("funet", "jarvis", "billy", "neville"))
                ):
                    s = dict(item)
                    s["retrieved_at"] = retrieved_at
                    s["role"] = "OFFICIAL_CONTENT"
                    out.append(s)

        # 3) official knowledge base
        if self._official is not None:
            try:
                hit = None
                if hasattr(self._official, "query"):
                    hit = self._official.query(topic)
                text_ans = None
                if hit is not None:
                    text_ans = getattr(hit, "answer", None) or getattr(hit, "text", None)
                    if text_ans is None and isinstance(hit, dict):
                        text_ans = hit.get("answer") or hit.get("text")
                if not text_ans and hasattr(self._official, "answer_or_none"):
                    text_ans = self._official.answer_or_none(topic)
                if isinstance(text_ans, str) and text_ans.strip():
                    out.append(
                        self._normalize_source(
                            {
                                "title": "Official Knowledge",
                                "url": "local://official_knowledge",
                                "snippet": text_ans[:400],
                                "claim": text_ans[:240],
                                "kind": "FACT",
                                "authority": 0.9,
                                "source_type": "official_local",
                            },
                            retrieved_at,
                        )
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("official: %s", exc)

        # 4) semantic local search
        if self._semantic is not None:
            try:
                sem = self._semantic.search(user_id=user_id, text=topic, limit=5)
                pl = sem.get("payload") or {}
                for c in (pl.get("candidates") or pl.get("concepts") or [])[:5]:
                    if isinstance(c, dict):
                        out.append(
                            self._normalize_source(
                                {
                                    "title": c.get("name") or c.get("label") or "Semantic",
                                    "url": f"local://semantic/{c.get('id') or 'c'}",
                                    "snippet": str(c.get("description") or c.get("text") or c)[:300],
                                    "claim": str(c.get("name") or c.get("label") or ""),
                                    "kind": "FACT",
                                    "authority": float(c.get("confidence") or 0.55),
                                    "source_type": "semantic_local",
                                },
                                retrieved_at,
                            )
                        )
            except Exception as exc:  # noqa: BLE001
                logger.debug("semantic: %s", exc)

        # 5) multimodal image OCR text as research hint (MEDIA_CONTENT)
        if image and self._multimodal is not None:
            try:
                perc = self._multimodal.perceive(
                    user_id=user_id,
                    text=topic,
                    image=image,
                    consent_analyze=False,
                )
                img_p = ((perc.get("payload") or {}).get("perceptions") or {}).get("image") or {}
                ocr = img_p.get("ocrText")
                if ocr:
                    out.append(
                        self._normalize_source(
                            {
                                "title": "Image OCR",
                                "url": f"local://image/{image.get('ref') or image.get('mediaId') or 'img'}",
                                "snippet": str(ocr)[:300],
                                "claim": str(ocr)[:200],
                                "kind": "ESTIMATE",
                                "authority": 0.4,
                                "source_type": "multimodal",
                                "role": "MEDIA_CONTENT",
                            },
                            retrieved_at,
                        )
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("multimodal research: %s", exc)

        # 6) web via existing WebSearchEngine only (no arbitrary URL fetch / SSRF)
        if allow_web and not offline and self._websearch is not None:
            try:
                results = self._websearch.search(topic[:120])
                for r in results[: task["source_requirements"]["maxSources"]]:
                    title = getattr(r, "title", None) or (r.get("title") if isinstance(r, dict) else "")
                    url = getattr(r, "url", None) or (r.get("url") if isinstance(r, dict) else "")
                    snippet = getattr(r, "snippet", None) or (
                        r.get("snippet") if isinstance(r, dict) else ""
                    )
                    if not self._safe_http_url(str(url or "")):
                        continue
                    out.append(
                        self._normalize_source(
                            {
                                "title": title or "Web",
                                "url": url,
                                "snippet": snippet,
                                "claim": snippet[:200] if snippet else title,
                                "kind": "ESTIMATE",
                                "authority": 0.45,
                                "source_type": "web",
                                "role": "EXTERNAL_CONTENT",
                            },
                            retrieved_at,
                        )
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("websearch: %s", exc)
                out.append(
                    {
                        "id": "web_failure",
                        "title": "Web search unavailable",
                        "url": "local://error/websearch",
                        "snippet": "Connexion web indisponible ou source inaccessible.",
                        "claim": None,
                        "kind": "HYPOTHESIS",
                        "authority": 0.0,
                        "source_type": "error",
                        "retrieved_at": retrieved_at,
                        "failure": True,
                    }
                )

        # dedupe by url/title
        seen: set[str] = set()
        unique: list[dict[str, Any]] = []
        for s in out:
            key = str(s.get("url") or s.get("title") or s.get("id"))
            if key in seen:
                continue
            seen.add(key)
            unique.append(s)

        return unique[: task["source_requirements"]["maxSources"] + 4]

    def _normalize_source(
        self, raw: dict[str, Any], retrieved_at: str, default_type: str = "unknown"
    ) -> dict[str, Any]:
        kind = str(raw.get("kind") or "ESTIMATE").upper()
        if kind not in _CLAIM_KINDS:
            kind = "ESTIMATE"
        url = str(raw.get("url") or raw.get("source") or "")
        return {
            "id": str(raw.get("id") or uuid.uuid4()),
            "title": str(raw.get("title") or "Source")[:200],
            "url": url[:500],
            "snippet": str(raw.get("snippet") or raw.get("text") or "")[:500],
            "claim": raw.get("claim") or raw.get("snippet") or raw.get("text"),
            "kind": kind,
            "authority": _clamp(float(raw.get("authority") if raw.get("authority") is not None else 0.5)),
            "freshness": raw.get("freshness") or "unknown",
            "published_at": raw.get("published_at") or raw.get("publishedAt"),
            "updated_at": raw.get("updated_at") or raw.get("updatedAt"),
            "retrieved_at": retrieved_at,
            "source_type": raw.get("source_type") or default_type,
            "role": raw.get("role") or (
                "OFFICIAL_CONTENT"
                if (raw.get("source_type") or default_type) == "official_local"
                else "EXTERNAL_CONTENT"
            ),
            "systemInstruction": False,
            "independence_group": raw.get("independence_group")
            or raw.get("group")
            or (raw.get("source_type") or default_type),
        }

    def _evaluate_sources(self, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for s in sources:
            auth = float(s.get("authority") or 0.5)
            fresh_bonus = 0.1 if s.get("freshness") == "fresh" else 0.0
            if s.get("source_type") == "official_local":
                auth = max(auth, 0.9)
            if s.get("injectionFlagged"):
                auth = min(auth, 0.2)
            if s.get("failure"):
                auth = 0.0
            quality = _clamp(auth + fresh_bonus)
            out.append(
                {
                    **s,
                    "quality": round(quality, 3),
                    "confidence": round(quality, 3),
                    "epistemic": "untrusted_web"
                    if s.get("source_type") == "web"
                    else "local_or_official",
                }
            )
        out.sort(key=lambda x: float(x.get("quality") or 0), reverse=True)
        return out

    def _extract_claims(self, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        claims = []
        for s in sources:
            if s.get("failure") or not s.get("claim"):
                continue
            claims.append(
                {
                    "id": str(uuid.uuid4()),
                    "text": str(s["claim"])[:300],
                    "kind": s.get("kind") or "ESTIMATE",
                    "source": s.get("url") or s.get("title"),
                    "sourceId": s.get("id"),
                    "source_type": s.get("source_type"),
                    "independence_group": s.get("independence_group"),
                    "timestamp": s.get("published_at") or s.get("retrieved_at"),
                    "confidence": s.get("confidence") or s.get("quality") or 0.5,
                    "evidence": s.get("snippet"),
                    "injectionFlagged": bool(s.get("injectionFlagged")),
                }
            )
        return claims

    def _detect_contradictions(
        self, claims: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Detect opposing claims (explicit polarity or injected conflict markers)."""
        contradictions: list[dict[str, Any]] = []
        # explicit conflict tags in text: "CONFLICT:A=..." handled via polarity words
        positives = []
        negatives = []
        for c in claims:
            t = str(c.get("text") or "").lower()
            if c.get("injectionFlagged"):
                continue
            if any(
                w in t
                for w in (
                    " n'est pas ",
                    " ne sont pas ",
                    "false",
                    "faux",
                    "incorrect",
                    "myth",
                    "pas fondateur",
                    "not the",
                )
            ):
                negatives.append(c)
            else:
                positives.append(c)

        # same topic keywords with opposite polarity from different groups
        for n in negatives:
            n_tokens = set(re.findall(r"[a-zA-Zàâäéèêëïîôùûüç]{4,}", str(n.get("text") or "").lower()))
            for p in positives:
                if p.get("independence_group") == n.get("independence_group") and p.get(
                    "sourceId"
                ) == n.get("sourceId"):
                    continue
                p_tokens = set(
                    re.findall(r"[a-zA-Zàâäéèêëïîôùûüç]{4,}", str(p.get("text") or "").lower())
                )
                overlap = n_tokens & p_tokens
                if len(overlap) >= 1:
                    contradictions.append(
                        {
                            "claimA": p,
                            "claimB": n,
                            "resolution": "unresolved",
                            "reason": (
                                "Sources divergentes — ne pas choisir arbitrairement."
                            ),
                            "sharedTokens": list(overlap)[:8],
                        }
                    )
        # also: two injected sources with conflict=true pair
        by_conflict = [c for c in claims if "conflict_key" in str(c.get("text") or "")]
        # host may pass claims with opposite values via kind OPINION vs FACT same subject
        return contradictions[:10]

    def _synthesize(
        self,
        task: dict[str, Any],
        claims: list[dict[str, Any]],
        contradictions: list[dict[str, Any]],
        sources: list[dict[str, Any]],
        presentation: dict[str, Any],
        offline: bool,
    ) -> dict[str, Any]:
        confirmed = []
        uncertain = []
        for c in claims:
            if c.get("injectionFlagged"):
                uncertain.append({**c, "reason": "contenu externe / injection isolée"})
                continue
            if c.get("kind") in {"OPINION", "PREDICTION", "HYPOTHESIS"}:
                uncertain.append(c)
                continue
            if float(c.get("confidence") or 0) >= 0.75 and c.get("source_type") in {
                "official_local",
                "semantic_local",
            }:
                confirmed.append(c)
            elif float(c.get("confidence") or 0) >= 0.7 and not contradictions:
                confirmed.append({**c, "kind": c.get("kind") or "ESTIMATE"})
            else:
                uncertain.append(c)

        # if contradictions, demote overlapping confirmed
        if contradictions:
            conflicted_ids = set()
            for ct in contradictions:
                for side in ("claimA", "claimB"):
                    cid = (ct.get(side) or {}).get("id")
                    if cid:
                        conflicted_ids.add(cid)
            still = []
            for c in confirmed:
                if c.get("id") in conflicted_ids:
                    uncertain.append(
                        {**c, "reason": "en contradiction avec une autre source"}
                    )
                else:
                    still.append(c)
            confirmed = still

        citations = []
        for s in sources:
            if s.get("failure") or not s.get("url"):
                continue
            # never fabricate — only real retrieved refs
            citations.append(
                {
                    "title": s.get("title"),
                    "url": s.get("url"),
                    "retrieved_at": s.get("retrieved_at"),
                    "source_type": s.get("source_type"),
                    "confidence": s.get("confidence"),
                }
            )

        if not claims and not sources:
            summary = (
                "Je n'ai pas trouvé suffisamment d'informations fiables."
                + (" (mode hors-ligne)." if offline else "")
            )
            confidence = 0.0
        elif contradictions and not confirmed:
            summary = (
                "Les sources disponibles divergent. "
                "Je ne peux pas confirmer avec certitude — voici les positions."
            )
            confidence = 0.35
        elif confirmed:
            bits = [str(c.get("text"))[:120] for c in confirmed[:3]]
            if presentation.get("responseLength") == "short":
                summary = "Résumé confirmé : " + " | ".join(bits)
            else:
                summary = (
                    "Éléments réellement confirmés : "
                    + " ; ".join(bits)
                    + (
                        f" — {len(uncertain)} élément(s) non confirmé(s)."
                        if uncertain
                        else ""
                    )
                )
            confidence = min(0.95, sum(float(c.get("confidence") or 0) for c in confirmed) / len(confirmed))
        else:
            summary = (
                "Les sources disponibles ne permettent pas de confirmer cela avec certitude."
            )
            confidence = 0.3

        return {
            "summary": summary,
            "confirmed": confirmed,
            "uncertain": uncertain,
            "contradictions": contradictions,
            "citations": citations,
            "confidence": round(confidence, 3),
            "epistemic": "mixed" if uncertain or contradictions else "confirmed_local",
            "preferUncertaintyToInvention": True,
            "offline": offline,
        }

    def _build_comparison(
        self, claims: list[dict[str, Any]], contradictions: list[dict[str, Any]]
    ) -> dict[str, Any]:
        if contradictions:
            rows = []
            for ct in contradictions:
                rows.append(
                    {
                        "positionA": (ct.get("claimA") or {}).get("text"),
                        "positionB": (ct.get("claimB") or {}).get("text"),
                        "evidence": ct.get("reason"),
                        "confidence": "low",
                    }
                )
            return {
                "type": "contradiction",
                "rows": rows,
                "decisionRemainsWithUser": True,
            }
        return {
            "type": "aligned" if claims else "empty",
            "rows": [{"claim": c.get("text"), "kind": c.get("kind")} for c in claims[:6]],
            "decisionRemainsWithUser": True,
        }

    def _presentation(self, user_id: str, task: dict[str, Any]) -> dict[str, Any]:
        response_length = "normal"
        if self._user_model is not None:
            try:
                ad = self._user_model.adapt(user_id=user_id, text=task.get("topic") or "")
                style = (ad.get("payload") or {}).get("style") or {}
                response_length = style.get("responseLength") or "normal"
            except Exception:  # noqa: BLE001
                pass
        fmt = "summary_plus_sources"
        if task.get("required_depth") in {"DEEP", "EXPERT"} or response_length == "detailed":
            fmt = "summary_evidence_comparison_conclusion"
        elif response_length == "short":
            fmt = "summary_plus_sources"
        return {
            "responseLength": response_length,
            "format": fmt,
            "factsNotDistortedByPrefs": True,
        }

    # ── safety / cache ──────────────────────────────────────────

    def _sanitize_query(self, text: str, context: dict[str, Any] | None) -> str:
        cleaned = re.sub(
            r"\b(?:password|token|secret|api[_-]?key)\s*[:=]\s*\S+",
            "[redacted]",
            text or "",
            flags=re.I,
        )
        # do not append private conversation dumps
        if context and context.get("privateConversation"):
            # ignore private conversation content for external research
            pass
        return cleaned[:300]

    def _safe_http_url(self, url: str) -> bool:
        if not url or url.startswith("local://"):
            return True
        try:
            p = urlparse(url)
        except Exception:  # noqa: BLE001
            return False
        if p.scheme not in {"http", "https"}:
            return False
        host = (p.hostname or "").lower()
        # SSRF guard: block localhost / private nets
        if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
            return False
        if host.startswith("10.") or host.startswith("192.168.") or host.startswith("169.254."):
            return False
        if re.match(r"^172\.(1[6-9]|2\d|3[0-1])\.", host):
            return False
        return True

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

    def _cache_get(self, user_id: str, key: str) -> dict[str, Any] | None:
        if self._optimize is not None and hasattr(self._optimize, "cache_get"):
            try:
                r = self._optimize.cache_get(user_id=user_id, key=f"research:{key}")
                pl = r.get("payload") or {}
                if pl.get("hit") and isinstance(pl.get("value"), dict):
                    return pl["value"]
            except Exception:  # noqa: BLE001
                pass
        item = self._local_cache.get(key)
        if not item:
            return None
        if float(item.get("expires_at") or 0) < _now():
            self._local_cache.pop(key, None)
            return None
        self._local_cache.move_to_end(key)
        return item.get("value")

    def _cache_put(
        self,
        user_id: str,
        key: str,
        value: dict[str, Any],
        task: dict[str, Any],
    ) -> None:
        ttl = 60.0 if task.get("volatile") else 600.0
        entry = {"value": value, "expires_at": _now() + ttl}
        if self._optimize is not None and hasattr(self._optimize, "cache_put"):
            try:
                self._optimize.cache_put(
                    user_id=user_id,
                    key=f"research:{key}",
                    value=value,
                    ttlSeconds=ttl,
                )
            except Exception:  # noqa: BLE001
                pass
        self._local_cache[key] = entry
        self._local_cache.move_to_end(key)
        while len(self._local_cache) > self._cache_max:
            self._local_cache.popitem(last=False)
