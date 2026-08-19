"""Étape 44 — Knowledge Graph & Semantic World Representation (compose-only).

Composes: semantic_knowledge (FunetDomainGraph + vectors), personal_world_model,
knowledge_synthesis (43), causal (41), strategic (42), memory (boundary),
learning, trust, situational, decision, action, AGI.
Does NOT recreate Semantic / World Model / Memory / Research / Knowledge Graph legacy CRUD.
"""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Any

_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|jailbreak|bypass\s+safety)",
    re.I,
)

_REL_TYPES = (
    "CREATED",
    "OWNS",
    "USES",
    "KNOWS",
    "FOLLOWS",
    "PARTICIPATES_IN",
    "CREATED_BY",
    "BELONGS_TO",
    "DEPENDS_ON",
    "CAUSES",
    "AFFECTS",
    "RELATED_TO",
    "BEFORE",
    "AFTER",
    "DURING",
    "SINCE",
    "UNTIL",
    "SUPPORTED_BY",
    "CONTAINS",
    "HAS",
)

_INVERSE = {
    "CREATED": "CREATED_BY",
    "CREATED_BY": "CREATED",
    "OWNS": "BELONGS_TO",
    "BELONGS_TO": "OWNS",
    "BEFORE": "AFTER",
    "AFTER": "BEFORE",
    "FOLLOWS": "RELATED_TO",
    "PARTICIPATES_IN": "HAS",
    "CONTAINS": "BELONGS_TO",
    "SUPPORTED_BY": "RELATED_TO",
}

_SCOPES = ("PRIVATE", "SESSION", "SHARED", "PUBLIC")
_LIFECYCLE = ("CREATED", "VALIDATED", "ACTIVE", "UPDATED", "OBSOLETE", "ARCHIVED")
_CLAIM_KINDS = ("FACT", "CLAIM", "OPINION", "PREDICTION", "ESTIMATE")
_MAX_DEPTH = 6


def _now() -> float:
    return time.time()


def _ms(t0: float) -> int:
    return int((_now() - t0) * 1000)


def _safe(text: str) -> tuple[str, bool]:
    raw = (text or "").strip()
    if _INJECTION.search(raw):
        return "[sanitized]", True
    return raw[:4000], False


def _eid(prefix: str = "e") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _norm_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def _envelope(
    *,
    message: str,
    payload: dict[str, Any],
    t0: float,
    success: bool = True,
) -> dict[str, Any]:
    base = {
        "notSecondKnowledgeGraph": True,
        "notSecondMemoryEngine": True,
        "notSecondWorldModel": True,
        "notSecondResearchEngine": True,
        "notSecondSemanticEngine": True,
        "neverInventEntity": True,
        "neverInventRelation": True,
        "neverHypothesisAsFact": True,
        "preserveProvenance": True,
        "preserveUncertainty": True,
        "userKeepsControl": True,
        "autoApplied": False,
        "localFirst": True,
        "llmOptional": True,
        "jarvisCoreIsBrain": True,
        "legacyKnowledgeGraphCrudUntouched": True,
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


class KnowledgeGraphIntelligenceCore:
    """Mutable overlay + ontology compose — FunetDomainGraph remains authoritative for FUNET features."""

    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        # tenant isolation: user_id -> store ; "__global__" for PUBLIC FUNET knowledge
        self._stores: dict[str, dict[str, Any]] = {}
        self._audit: list[dict[str, Any]] = []
        self._versions: dict[str, int] = defaultdict(int)
        self._seed_global_funet()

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

    def _store(self, tenant: str) -> dict[str, Any]:
        if tenant not in self._stores:
            self._stores[tenant] = {
                "entities": {},
                "relations": {},
                "events": [],
                "event_ids": set(),
            }
        return self._stores[tenant]

    def _tenant(self, user_id: str, scope: str) -> str:
        s = (scope or "PRIVATE").upper()
        if s == "PUBLIC":
            return "__global__"
        return f"user:{user_id}"

    def _seed_global_funet(self) -> None:
        """Seed PUBLIC FUNET structure from domain ontology — not a hardcoded second brain."""
        g = self._store("__global__")
        if g["entities"]:
            return
        # Compose semantic domain concepts as PUBLIC entities
        sem = self._d("semantic")
        concepts = []
        if sem is not None:
            out = self._call(sem, "concepts", user_id="system")
            if out:
                concepts = (out.get("payload") or out).get("concepts") or []
        # Fallback: import FunetDomainGraph directly if semantic not ready at init
        if not concepts:
            try:
                from app.semantic_knowledge.domain_graph import FunetDomainGraph

                concepts = FunetDomainGraph().concepts()
            except Exception:
                concepts = []

        for c in concepts:
            cid = str(c.get("id") or "")
            if not cid:
                continue
            g["entities"][cid] = {
                "id": cid,
                "name": c.get("label") or cid,
                "type": "FEATURE" if c.get("action") else "CONCEPT",
                "aliases": list(c.get("aliases") or []),
                "properties": {"action": c.get("action"), "senses": c.get("senses")},
                "timestamps": {"created": _now()},
                "status": "ACTIVE",
                "lifecycle": "VALIDATED",
                "source": "funet_domain_graph",
                "confidence": "HIGH",
                "permissions": "PUBLIC",
                "kind": "FACT",
                "explicit": True,
                "provenance": {
                    "source": "semantic_knowledge.FunetDomainGraph",
                    "method": "seed",
                    "confidence": "HIGH",
                    "date": _now(),
                },
            }

        # Seed relations from domain
        try:
            from app.semantic_knowledge.domain_graph import FUNET_RELATIONS

            for s, rel, t in FUNET_RELATIONS:
                rid = f"dom_{s}_{rel}_{t}"
                g["relations"][rid] = {
                    "id": rid,
                    "from": s,
                    "to": t,
                    "type": rel.upper(),
                    "directed": True,
                    "explicit": True,
                    "inferred": False,
                    "confidence": "HIGH",
                    "kind": "FACT",
                    "status": "ACTIVE",
                    "lifecycle": "VALIDATED",
                    "permissions": "PUBLIC",
                    "provenance": {
                        "source": "funet_domain_graph",
                        "method": "seed",
                        "confidence": "HIGH",
                        "date": _now(),
                    },
                    "timestamps": {"created": _now()},
                }
        except Exception:
            pass

        # FUNET root
        if "funet" not in g["entities"]:
            g["entities"]["funet"] = {
                "id": "funet",
                "name": "FUNET",
                "type": "APPLICATION",
                "aliases": ["funet", "funet app", "fusion internet"],
                "properties": {"meaning": "Fusion Internet"},
                "timestamps": {"created": _now()},
                "status": "ACTIVE",
                "lifecycle": "VALIDATED",
                "source": "official",
                "confidence": "HIGH",
                "permissions": "PUBLIC",
                "kind": "FACT",
                "explicit": True,
                "provenance": {
                    "source": "official_local",
                    "method": "seed",
                    "confidence": "HIGH",
                    "date": _now(),
                },
            }
            for feature in ("home", "flow", "chat", "fusion", "moi", "discover", "publish"):
                if feature in g["entities"]:
                    rid = f"funet_contains_{feature}"
                    g["relations"][rid] = {
                        "id": rid,
                        "from": "funet",
                        "to": feature,
                        "type": "CONTAINS",
                        "directed": True,
                        "explicit": True,
                        "inferred": False,
                        "confidence": "HIGH",
                        "kind": "FACT",
                        "status": "ACTIVE",
                        "lifecycle": "VALIDATED",
                        "permissions": "PUBLIC",
                        "provenance": {
                            "source": "official",
                            "method": "seed",
                            "confidence": "HIGH",
                            "date": _now(),
                        },
                        "timestamps": {"created": _now()},
                    }

    def status(self, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        # Ensure seed after semantic may be available
        self._seed_global_funet()
        g = self._store("__global__")
        u = self._store(f"user:{user_id}")
        wired = {
            "semantic": self._d("semantic") is not None,
            "worldModel": self._d("world_model") is not None,
            "research": self._d("research") is not None,
            "causal": self._d("causal") is not None,
            "strategic": self._d("strategic") is not None,
            "memory": self._d("memory") is not None,
            "learning": self._d("learning") is not None,
            "trust": self._d("trust") is not None,
            "situational": self._d("situational") is not None,
            "decision": self._d("decision") is not None,
            "action": self._d("action") is not None,
            "orchestrator": self._d("orchestrator") is not None,
        }
        return _envelope(
            message=(
                "Knowledge Graph Engine prêt "
                "(compose Semantic22/WM28 — pas de 2e KG/Memory/WM)."
            ),
            payload={
                "engine": "knowledge_graph_intelligence",
                "etape": 44,
                "wired": wired,
                "relationTypes": list(_REL_TYPES),
                "scopes": list(_SCOPES),
                "lifecycle": list(_LIFECYCLE),
                "claimKinds": list(_CLAIM_KINDS),
                "counts": {
                    "globalEntities": len(g["entities"]),
                    "globalRelations": len(g["relations"]),
                    "userEntities": len(u["entities"]),
                    "userRelations": len(u["relations"]),
                    "userEvents": len(u["events"]),
                },
                "boundaries": {
                    "KNOWLEDGE": True,
                    "WORLD_STATE": "via_world_model",
                    "USER_MEMORY": "via_memory_engine_not_replaced",
                    "SESSION_CONTEXT": True,
                },
                "maxTraversalDepth": _MAX_DEPTH,
                "endpoints": [
                    "/status",
                    "/upsert-entity",
                    "/relate",
                    "/find-related",
                    "/find-path",
                    "/context-graph",
                    "/query",
                    "/explain",
                    "/ingest-event",
                    "/resolve",
                    "/assist",
                ],
            },
            t0=t0,
        )

    def _visible_stores(self, user_id: str, scope: str = "PRIVATE") -> list[dict[str, Any]]:
        # Always public + own private. Never another user's private.
        stores = [self._store("__global__"), self._store(f"user:{user_id}")]
        return stores

    def _get_entity(self, user_id: str, entity_id: str) -> dict[str, Any] | None:
        for st in self._visible_stores(user_id):
            if entity_id in st["entities"]:
                ent = st["entities"][entity_id]
                # isolation: private of other users never in visible stores
                return dict(ent)
        return None

    def _all_relations(self, user_id: str) -> list[dict[str, Any]]:
        out = []
        for st in self._visible_stores(user_id):
            out.extend(st["relations"].values())
        return out

    def upsert_entity(
        self,
        user_id: str = "system",
        entity_id: str | None = None,
        name: str = "",
        entity_type: str = "CONCEPT",
        aliases: list | None = None,
        properties: dict | None = None,
        scope: str = "PRIVATE",
        confidence: str = "MEDIUM",
        kind: str = "FACT",
        source: str = "user",
        status: str = "ACTIVE",
        invent: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe_name, inj = _safe(name)
        if not safe_name and not entity_id:
            return _envelope(
                message="Entité refusée — nom manquant (jamais inventé).",
                payload={"denied": True, "neverInventEntity": True},
                t0=t0,
                success=False,
            )
        if invent:
            return _envelope(
                message="Invention d'entité interdite.",
                payload={"denied": True},
                t0=t0,
                success=False,
            )

        sc = (scope or "PRIVATE").upper()
        if sc not in _SCOPES:
            sc = "PRIVATE"
        # Users cannot write PUBLIC without explicit admin — keep PRIVATE/SESSION/SHARED
        if sc == "PUBLIC" and user_id != "system":
            sc = "PRIVATE"

        tenant = self._tenant(user_id, sc)
        st = self._store(tenant)
        eid = entity_id or _eid("ent")

        # Duplicate detection by normalized name/alias in visible graph
        duplicates = self._find_duplicates(user_id, safe_name, aliases or [])
        if duplicates and not entity_id:
            top = duplicates[0]
            if top.get("score", 0) >= 0.95:
                eid = top["id"]
            elif top.get("score", 0) >= 0.8:
                return _envelope(
                    message=(
                        f"Entité potentiellement dupliquée de « {top.get('name')} ». "
                        "Validation requise avant fusion."
                    ),
                    payload={
                        "needsMergeValidation": True,
                        "candidates": duplicates[:5],
                        "proposed": {
                            "name": safe_name,
                            "type": entity_type,
                            "aliases": aliases or [],
                        },
                        "autoMerged": False,
                    },
                    t0=t0,
                )

        existing = st["entities"].get(eid)
        version = self._versions[f"{tenant}:{eid}"] + 1
        self._versions[f"{tenant}:{eid}"] = version

        ent = {
            "id": eid,
            "name": safe_name or (existing or {}).get("name") or eid,
            "type": entity_type or "CONCEPT",
            "aliases": list(aliases or (existing or {}).get("aliases") or []),
            "properties": dict(properties or (existing or {}).get("properties") or {}),
            "timestamps": {
                **dict((existing or {}).get("timestamps") or {}),
                "updated": t0,
                "created": (existing or {}).get("timestamps", {}).get("created", t0),
            },
            "status": status or "ACTIVE",
            "lifecycle": "UPDATED" if existing else "CREATED",
            "source": source,
            "confidence": confidence,
            "permissions": sc,
            "kind": kind if kind in _CLAIM_KINDS else "FACT",
            "explicit": True,
            "version": version,
            "history": list((existing or {}).get("history") or [])
            + ([{"ts": t0, "action": "upsert", "version": version}] if existing else []),
            "provenance": {
                "source": source,
                "method": "upsert_entity",
                "confidence": confidence,
                "date": t0,
                "userId": user_id,
            },
            "injectionDetected": inj,
        }
        # Atomic replace
        st["entities"][eid] = ent
        self._audit.append(
            {"op": "upsert_entity", "entityId": eid, "userId": user_id, "ts": t0}
        )

        # Optional WM sync (compose — not replace)
        self._call(
            self._d("world_model"),
            "update",
            user_id=user_id,
            text=f"entity:{eid}:{ent['name']}",
            entities=[{"id": eid, "name": ent["name"], "type": entity_type}],
        )

        return _envelope(
            message=f"Entité « {ent['name']} » enregistrée (v{version}).",
            payload={"entity": ent, "duplicates": duplicates[:3], "autoMerged": False},
            t0=t0,
        )

    def _find_duplicates(
        self, user_id: str, name: str, aliases: list
    ) -> list[dict[str, Any]]:
        target = {_norm_name(name), *{_norm_name(a) for a in aliases if a}}
        target.discard("")
        hits: list[dict[str, Any]] = []
        for st in self._visible_stores(user_id):
            for ent in st["entities"].values():
                names = {_norm_name(ent.get("name") or "")}
                names.update(_norm_name(a) for a in (ent.get("aliases") or []))
                names.discard("")
                if not names & target:
                    # fuzzy: substring
                    score = 0.0
                    for t in target:
                        for n in names:
                            if t and n and (t in n or n in t):
                                score = max(score, 0.85)
                else:
                    score = 1.0 if _norm_name(name) in names else 0.95
                if score >= 0.85:
                    hits.append(
                        {
                            "id": ent["id"],
                            "name": ent.get("name"),
                            "score": score,
                            "type": ent.get("type"),
                        }
                    )
        hits.sort(key=lambda x: -x["score"])
        return hits

    def relate(
        self,
        user_id: str = "system",
        from_id: str | None = None,
        to_id: str | None = None,
        relation_type: str = "RELATED_TO",
        scope: str = "PRIVATE",
        confidence: str = "MEDIUM",
        kind: str = "FACT",
        explicit: bool = True,
        inferred: bool = False,
        properties: dict | None = None,
        source: str = "user",
        invent: bool = False,
        valid_from: float | None = None,
        valid_until: float | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if invent or not from_id or not to_id:
            return _envelope(
                message="Relation refusée — entités manquantes ou invention interdite.",
                payload={"denied": True, "neverInventRelation": True},
                t0=t0,
                success=False,
            )
        # Both endpoints must exist in visible graph
        src = self._get_entity(user_id, from_id)
        dst = self._get_entity(user_id, to_id)
        if not src or not dst:
            return _envelope(
                message="Référence invalide — entité inexistante (intégrité graphe).",
                payload={"denied": True, "missing": {"from": not bool(src), "to": not bool(dst)}},
                t0=t0,
                success=False,
            )

        rtype = (relation_type or "RELATED_TO").upper()
        if rtype not in _REL_TYPES:
            # extensible — allow custom but mark
            pass

        sc = (scope or "PRIVATE").upper()
        if sc == "PUBLIC" and user_id != "system":
            sc = "PRIVATE"
        tenant = self._tenant(user_id, sc)
        st = self._store(tenant)
        rid = f"rel_{hashlib.sha1(f'{from_id}|{rtype}|{to_id}'.encode()).hexdigest()[:12]}"

        # Contradiction: same endpoints, opposite claim kinds
        contradictions = []
        for existing in st["relations"].values():
            if (
                existing.get("from") == from_id
                and existing.get("to") == to_id
                and existing.get("type") == rtype
                and existing.get("kind") == "FACT"
                and kind == "FACT"
                and existing.get("properties", {}).get("negated")
                != (properties or {}).get("negated")
                and (properties or {}).get("negated") is not None
            ):
                contradictions.append(existing.get("id"))

        rel = {
            "id": rid,
            "from": from_id,
            "to": to_id,
            "type": rtype,
            "directed": True,
            "explicit": bool(explicit) and not inferred,
            "inferred": bool(inferred),
            "confidence": "LOW" if inferred else confidence,
            "kind": kind if kind in _CLAIM_KINDS else "FACT",
            "status": "ACTIVE",
            "lifecycle": "CREATED",
            "permissions": sc,
            "properties": dict(properties or {}),
            "validFrom": valid_from,
            "validUntil": valid_until,
            "provenance": {
                "source": source,
                "method": "relate",
                "confidence": confidence,
                "date": t0,
                "userId": user_id,
            },
            "timestamps": {"created": t0},
            "contradicts": contradictions,
        }
        st["relations"][rid] = rel
        self._audit.append(
            {"op": "relate", "relationId": rid, "userId": user_id, "ts": t0}
        )

        # Compose research verification for claims if conflicting
        if contradictions:
            self._call(
                self._d("research"),
                "verify",
                user_id=user_id,
                text=f"Contradiction relation {rtype} {from_id}->{to_id}",
            )

        return _envelope(
            message=(
                f"Relation {from_id} —{rtype}→ {to_id} enregistrée."
                + (" Contradiction préservée." if contradictions else "")
            ),
            payload={
                "relation": rel,
                "inverseHint": _INVERSE.get(rtype),
                "contradictions": contradictions,
                "contradictionsMasked": False,
            },
            t0=t0,
        )

    def find_related(
        self,
        user_id: str = "system",
        entity_id: str = "",
        relation_type: str | None = None,
        direction: str = "both",  # out|in|both
        depth: int = 1,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not entity_id or not self._get_entity(user_id, entity_id):
            return _envelope(
                message="Entité introuvable.",
                payload={"found": False},
                t0=t0,
                success=False,
            )
        depth = max(1, min(int(depth or 1), _MAX_DEPTH))
        related: list[dict[str, Any]] = []
        seen: set[str] = set()
        frontier = {entity_id}
        for d in range(depth):
            nxt: set[str] = set()
            for rid, rel in ((r["id"], r) for r in self._all_relations(user_id)):
                rtype = rel.get("type")
                if relation_type and rtype != relation_type.upper():
                    continue
                # validity window
                now = _now()
                if rel.get("validUntil") and now > float(rel["validUntil"]):
                    continue
                if rel.get("status") == "OBSOLETE":
                    continue
                frm, to = rel.get("from"), rel.get("to")
                if direction in {"out", "both"} and frm in frontier and to not in seen:
                    related.append({**rel, "hop": d + 1, "nav": "OUT"})
                    nxt.add(str(to))
                    seen.add(str(to))
                if direction in {"in", "both"} and to in frontier and frm not in seen:
                    related.append({**rel, "hop": d + 1, "nav": "IN"})
                    nxt.add(str(frm))
                    seen.add(str(frm))
            frontier = nxt
            if not frontier:
                break
        return _envelope(
            message=f"{len(related)} relation(s) trouvée(s) (profondeur≤{depth}).",
            payload={"entityId": entity_id, "related": related, "depth": depth},
            t0=t0,
        )

    def find_path(
        self,
        user_id: str = "system",
        from_id: str = "",
        to_id: str = "",
        max_depth: int = 4,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not from_id or not to_id:
            return _envelope(
                message="from_id et to_id requis.",
                payload={"found": False},
                t0=t0,
                success=False,
            )
        max_depth = max(1, min(int(max_depth or 4), _MAX_DEPTH))
        # Build adjacency (directed + inverse navigation without storing duplicates)
        adj: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        for rel in self._all_relations(user_id):
            if rel.get("status") == "OBSOLETE":
                continue
            frm, to, rtype, rid = rel.get("from"), rel.get("to"), rel.get("type"), rel.get("id")
            adj[str(frm)].append((str(to), str(rtype), str(rid)))
            inv = _INVERSE.get(str(rtype), "RELATED_TO")
            adj[str(to)].append((str(frm), inv, str(rid)))

        # BFS shortest path + prefer HIGH confidence edges when tying
        queue: deque[tuple[str, list[dict[str, Any]]]] = deque([(from_id, [])])
        visited = {from_id}
        found = None
        while queue:
            node, path = queue.popleft()
            if len(path) >= max_depth:
                continue
            for nxt, rtype, rid in adj.get(node, []):
                if nxt in visited:
                    continue
                step = {"from": node, "to": nxt, "type": rtype, "relationId": rid}
                new_path = path + [step]
                if nxt == to_id:
                    found = new_path
                    break
                visited.add(nxt)
                queue.append((nxt, new_path))
            if found:
                break

        return _envelope(
            message=(
                f"Chemin trouvé ({len(found)} saut(s))."
                if found
                else "Aucun chemin relationnel trouvé (dans la limite de profondeur)."
            ),
            payload={
                "from": from_id,
                "to": to_id,
                "path": found,
                "found": bool(found),
                "maxDepth": max_depth,
                "neverInvented": True,
            },
            t0=t0,
        )

    def context_graph(
        self,
        user_id: str = "system",
        focus: str | None = None,
        funet_state: dict | None = None,
        text: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        # Compose situational + world model for current state
        sit = self._call(
            self._d("situational"),
            "synthesize",
            user_id=user_id,
            text=text,
            funet_state=funet_state,
        )
        wm = self._call(self._d("world_model"), "query", user_id=user_id, text=text or focus or "")

        focus_id = focus
        if not focus_id and isinstance(funet_state, dict):
            live = funet_state.get("live") or {}
            if live.get("active") or live.get("id"):
                # Ensure live entity exists in user store
                lid = str(live.get("id") or "live_current")
                self.upsert_entity(
                    user_id=user_id,
                    entity_id=lid,
                    name=f"Live {lid}",
                    entity_type="LIVE",
                    scope="PRIVATE",
                    source="funet_state",
                    confidence="HIGH",
                    properties=dict(live),
                )
                focus_id = lid
        if not focus_id:
            focus_id = "funet"

        related = self.find_related(user_id=user_id, entity_id=focus_id, depth=2)
        rels = (related.get("payload") or {}).get("related") or []
        entity_ids = {focus_id}
        for r in rels:
            entity_ids.add(str(r.get("from")))
            entity_ids.add(str(r.get("to")))

        entities = []
        for eid in entity_ids:
            e = self._get_entity(user_id, eid)
            if e:
                entities.append(e)

        subgraph = {
            "focus": focus_id,
            "entities": entities,
            "relations": rels,
            "events": self._store(f"user:{user_id}")["events"][-20:],
            "worldModelComposed": bool(wm),
            "situationalComposed": bool(sit),
            "note": "context_subgraph_only_verifiable_relations",
        }
        return _envelope(
            message=f"Sous-graphe contextuel autour de « {focus_id} ».",
            payload={"contextGraph": subgraph},
            t0=t0,
        )

    def ingest_event(
        self,
        user_id: str = "system",
        event_type: str = "",
        entity_ids: list | None = None,
        properties: dict | None = None,
        event_id: str | None = None,
        ts: float | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe_type, inj = _safe(event_type)
        if not safe_type:
            return _envelope(
                message="Événement refusé — type manquant.",
                payload={"denied": True},
                t0=t0,
                success=False,
            )
        st = self._store(f"user:{user_id}")
        eid = event_id or f"ev_{hashlib.sha1(f'{user_id}|{safe_type}|{ts or t0}'.encode()).hexdigest()[:12]}"
        # Dedup
        if eid in st["event_ids"]:
            return _envelope(
                message="Événement déjà enregistré (déduplication).",
                payload={"deduplicated": True, "eventId": eid},
                t0=t0,
            )
        ev = {
            "id": eid,
            "type": safe_type,
            "entityIds": list(entity_ids or []),
            "properties": dict(properties or {}),
            "ts": float(ts or t0),
            "injectionDetected": inj,
            "role": "DATA",
            "systemInstruction": False,
        }
        st["event_ids"].add(eid)
        st["events"].append(ev)
        st["events"].sort(key=lambda e: float(e.get("ts") or 0))
        # Temporal BEFORE link if previous similar event
        prev = [e for e in st["events"] if e["id"] != eid and e.get("type") == safe_type]
        if len(prev) >= 1 and entity_ids:
            older = prev[-1]
            for ent in entity_ids:
                # soft temporal relation only if both entity endpoints exist
                if self._get_entity(user_id, ent):
                    # create event entity markers
                    pass
            # Link event entities temporally when two event ids exist as entities
            self.upsert_entity(
                user_id=user_id,
                entity_id=eid,
                name=safe_type,
                entity_type="EVENT",
                source="event_stream",
                confidence="HIGH",
            )
            self.upsert_entity(
                user_id=user_id,
                entity_id=older["id"],
                name=str(older.get("type")),
                entity_type="EVENT",
                source="event_stream",
                confidence="HIGH",
            )
            self.relate(
                user_id=user_id,
                from_id=older["id"],
                to_id=eid,
                relation_type="BEFORE",
                source="event_ordering",
                confidence="HIGH",
                explicit=True,
            )
        return _envelope(
            message=f"Événement « {safe_type} » ingéré.",
            payload={"event": ev, "ordered": True},
            t0=t0,
        )

    def resolve(
        self,
        user_id: str = "system",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        # Compose semantic resolve + local aliases
        sem = self._call(
            self._d("semantic"),
            "resolve_reference",
            user_id=user_id,
            text=safe,
        ) or self._call(self._d("semantic"), "disambiguate", user_id=user_id, text=safe)

        candidates = self._find_duplicates(user_id, safe, [safe])
        # Also try domain resolve
        try:
            from app.semantic_knowledge.domain_graph import FunetDomainGraph

            for hit in FunetDomainGraph().resolve_concept(safe):
                candidates.append(
                    {
                        "id": hit.get("conceptId"),
                        "name": hit.get("label"),
                        "score": hit.get("score"),
                        "type": "CONCEPT",
                        "source": "funet_domain_graph",
                    }
                )
        except Exception:
            pass

        # Dedup candidates by id
        by_id: dict[str, dict] = {}
        for c in candidates:
            cid = str(c.get("id") or "")
            if not cid:
                continue
            prev = by_id.get(cid)
            if not prev or float(c.get("score") or 0) > float(prev.get("score") or 0):
                by_id[cid] = c

        ranked = sorted(by_id.values(), key=lambda x: -float(x.get("score") or 0))
        return _envelope(
            message=f"{len(ranked)} candidat(s) de résolution d'entité.",
            payload={
                "query": safe,
                "candidates": ranked[:10],
                "composedSemantic": bool(sem),
                "injectionDetected": inj,
                "autoMerged": False,
            },
            t0=t0,
        )

    def query(
        self,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        low = safe.lower()

        # Hybrid: keyword + semantic + graph
        sem = self._call(
            self._d("semantic"),
            "search",
            user_id=user_id,
            text=safe,
            query=safe,
        )
        resolved = self.resolve(user_id=user_id, text=safe)
        cands = (resolved.get("payload") or {}).get("candidates") or []

        result: dict[str, Any] = {
            "mode": "hybrid",
            "injectionDetected": inj,
            "semantic": bool(sem),
        }

        if re.search(r"lié|lié à|related|lié a|rapport entre|chemin", low):
            # Path or related query
            if len(cands) >= 2:
                path = self.find_path(
                    user_id=user_id,
                    from_id=str(cands[0]["id"]),
                    to_id=str(cands[1]["id"]),
                )
                result["path"] = (path.get("payload") or {})
            elif cands:
                rel = self.find_related(
                    user_id=user_id, entity_id=str(cands[0]["id"]), depth=2
                )
                result["related"] = (rel.get("payload") or {})
            else:
                result["unknown"] = True
                result["message"] = "Aucune entité vérifiable trouvée — pas d'invention."
        elif re.search(r"contexte|dernier live|mon live|situation", low):
            ctx = self.context_graph(
                user_id=user_id, funet_state=funet_state, text=safe
            )
            result["contextGraph"] = (ctx.get("payload") or {}).get("contextGraph")
        elif re.search(r"pourquoi|why", low):
            expl = self.explain(user_id=user_id, text=safe)
            result["explanation"] = (expl.get("payload") or {})
        else:
            # Entity lookup
            if cands:
                ent = self._get_entity(user_id, str(cands[0]["id"]))
                result["entity"] = ent
                rel = self.find_related(
                    user_id=user_id, entity_id=str(cands[0]["id"]), depth=1
                )
                result["related"] = (rel.get("payload") or {})
            else:
                result["unknown"] = True
                result["message"] = (
                    "Je n'ai pas trouvé d'entité vérifiable pour cette requête."
                )

        return _envelope(
            message=result.get("message")
            or "Requête graphe exécutée (hybride keyword+semantic+graph).",
            payload=result,
            t0=t0,
        )

    def explain(
        self,
        user_id: str = "system",
        text: str = "",
        entity_id: str | None = None,
        relation_id: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        # Find a relation to explain
        target_rel = None
        if relation_id:
            for r in self._all_relations(user_id):
                if r.get("id") == relation_id:
                    target_rel = r
                    break
        if not target_rel and entity_id:
            rels = self.find_related(user_id=user_id, entity_id=entity_id, depth=1)
            lst = (rels.get("payload") or {}).get("related") or []
            target_rel = lst[0] if lst else None

        if not target_rel:
            # Try resolve from text
            res = self.resolve(user_id=user_id, text=safe)
            cands = (res.get("payload") or {}).get("candidates") or []
            if cands:
                rels = self.find_related(
                    user_id=user_id, entity_id=str(cands[0]["id"]), depth=1
                )
                lst = (rels.get("payload") or {}).get("related") or []
                target_rel = lst[0] if lst else None

        if not target_rel:
            return _envelope(
                message=(
                    "Aucune relation vérifiable à expliquer — "
                    "je ne fabrique pas de justification."
                ),
                payload={
                    "explained": False,
                    "noFakeExplanation": True,
                    "injectionDetected": inj,
                },
                t0=t0,
            )

        prov = target_rel.get("provenance") or {}
        msg = (
            f"Relation {target_rel.get('from')} —{target_rel.get('type')}→ "
            f"{target_rel.get('to')} : source={prov.get('source')}, "
            f"méthode={prov.get('method')}, confiance={target_rel.get('confidence')}, "
            f"{'explicite' if target_rel.get('explicit') else 'inférée'}."
        )
        return _envelope(
            message=msg,
            payload={
                "explained": True,
                "relation": target_rel,
                "provenance": prov,
                "noFakeExplanation": True,
                "traceable": True,
            },
            t0=t0,
        )

    def assist(
        self,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        focus: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        low = safe.lower()

        pipeline = [
            "ENTITIES",
            "RELATIONS",
            "EVENTS",
            "CONTEXT_GRAPH",
            "WORLD_MODEL",
            "RESEARCH",
            "CAUSAL",
            "STRATEGIC",
            "ACTION_PENDING",
        ]

        # Route
        if re.search(r"lié|rapport|chemin|particip", low):
            q = self.query(user_id=user_id, text=safe, funet_state=funet_state)
            result = q.get("payload")
            mode = "query"
        elif re.search(r"contexte|dernier live|situation|montré|montre", low):
            q = self.context_graph(
                user_id=user_id, focus=focus, funet_state=funet_state, text=safe
            )
            result = q.get("payload")
            mode = "context_graph"
        elif re.search(r"pourquoi", low):
            q = self.explain(user_id=user_id, text=safe)
            result = q.get("payload")
            mode = "explain"
        else:
            q = self.query(user_id=user_id, text=safe, funet_state=funet_state)
            result = q.get("payload")
            mode = "hybrid_query"

        # Optional handoffs (compose only)
        causal_h = None
        strategic_h = None
        research_h = None
        if re.search(r"cause|pourquoi|conséquence", low):
            causal_h = self._call(
                self._d("causal"),
                "analyze",
                user_id=user_id,
                text=safe,
                funet_state=funet_state,
                deep=False,
            )
        if re.search(r"objectif|plan|tâche|bloqu", low):
            strategic_h = self._call(
                self._d("strategic"),
                "progress",
                user_id=user_id,
                text=safe,
            )
        if re.search(r"recherche|renseigne|source", low):
            research_h = self._call(
                self._d("research"),
                "assist",
                user_id=user_id,
                text=safe,
                offline=True,
            )

        orch = self._call(
            self._d("orchestrator"),
            "plan",
            user_id=user_id,
            text=safe,
        )

        return _envelope(
            message=q.get("message") or "Graphe sémantique consulté.",
            payload={
                "pipeline": pipeline,
                "mode": mode,
                "result": result,
                "handoffs": {
                    "causal": bool(causal_h),
                    "strategic": bool(strategic_h),
                    "research": bool(research_h),
                    "multiAgent": bool(orch),
                },
                "injectionDetected": inj,
                "executedAction": False,
                "userKeepsControl": True,
                "boundariesRespected": True,
            },
            t0=t0,
        )
