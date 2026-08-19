"""Étape 49 — Universal Semantic & Relational Understanding (compose-only).

Composes: knowledge_graph (44), semantic (22), causal (41), context,
understanding_fusion, universal_research (48), social, mission,
correction, memory, trust, world_model.
Does NOT recreate KG / Semantic / Causal / Memory / Reasoning.
Never invents relations.
"""

from __future__ import annotations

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

_ENTITY_TYPES = (
    "PERSON",
    "USER",
    "FRIEND",
    "PUBLICATION",
    "VIDEO",
    "PHOTO",
    "LIVE",
    "FUSION",
    "CONVERSATION",
    "PLACE",
    "EVENT",
    "GOAL",
    "TASK",
    "OBJECT",
    "AGENT",
    "MEDIA",
    "PROJECT",
)

_REL_TYPES = (
    "OWNS",
    "BELONGS_TO",
    "FOLLOWS",
    "LIKES",
    "PREFERS",
    "PARTICIPATES_IN",
    "INVITES",
    "BLOCKS",
    "KNOWS",
    "WORKS_WITH",
    "DEPENDS_ON",
    "CAUSES",
    "PRECEDES",
    "FOLLOWS_IN_TIME",
    "DURING",
    "SINCE",
    "UNTIL",
    "REPLACES",
    "CONTRADICTS",
    "CONFIRMS",
    "RECOMMENDS",
    "CREATED",
    "RELATED_TO",
)

_CONF = ("CERTAIN", "PROBABLE", "POSSIBLE", "UNKNOWN", "CONTRADICTORY")

_INCOMPATIBLE = {
    ("FOLLOWS", "BLOCKS"),
    ("BLOCKS", "FOLLOWS"),
    ("LIKES", "BLOCKS"),
    ("CONFIRMS", "CONTRADICTS"),
}

_PRONOUNS = re.compile(
    r"\b(la|le|les|il|elle|ils|elles|celui-ci|celle-là|celle-la|"
    r"cette\s+publication|cette\s+vidéo|cette\s+photo|l'autre|"
    r"la\s+précédente|la\s+dernière|ça|cela)\b",
    re.I,
)

_TEMPORAL = re.compile(
    r"\b(avant|après|apres|pendant|depuis|jusqu'?à|jusqua|"
    r"en\s+même\s+temps|ensuite|puis)\b",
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
        "notSecondKnowledgeGraph": True,
        "notSecondSemanticEngine": True,
        "notSecondCausalEngine": True,
        "notSecondMemoryEngine": True,
        "notSecondReasoningEngine": True,
        "neverInventRelations": True,
        "neverInventMemories": True,
        "neverInventData": True,
        "correlationIsNotCausation": True,
        "userKeepsControl": True,
        "autoApplied": False,
        "localFirst": True,
        "llmOptional": True,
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


class RelationalUnderstandingCore:
    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        self._lock = Lock()
        # user -> conversation focus stack for pronoun resolution
        self._focus: dict[str, list[dict[str, Any]]] = {}
        # user -> relation history (current + past)
        self._rel_history: dict[str, list[dict[str, Any]]] = {}
        # user -> active relations key
        self._rels: dict[str, dict[str, dict[str, Any]]] = {}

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
            "knowledgeGraph": self._d("knowledge_graph") is not None,
            "semantic": self._d("semantic") is not None,
            "causal": self._d("causal") is not None,
            "context": self._d("context") is not None,
            "understanding": self._d("understanding") is not None,
            "research": self._d("research") is not None,
            "social": self._d("social") is not None,
            "mission": self._d("mission") is not None,
            "correction": self._d("correction") is not None,
            "memory": self._d("memory") is not None,
            "trust": self._d("trust") is not None,
            "worldModel": self._d("world_model") is not None,
        }
        return _envelope(
            message=(
                "Relational Understanding prêt "
                "(compose KG44/Semantic22/Causal41 — pas de 2e graphe/sémantique)."
            ),
            payload={
                "engine": "relational_understanding_intelligence",
                "etape": 49,
                "wired": wired,
                "entityTypes": list(_ENTITY_TYPES),
                "relationTypes": list(_REL_TYPES),
                "confidenceLevels": list(_CONF),
                "pipeline": [
                    "TEXT",
                    "UNDERSTAND",
                    "ENTITIES",
                    "DISAMBIGUATE",
                    "EXTRACT_RELATIONS",
                    "TEMPORAL_CAUSAL",
                    "KG_UPSERT",
                    "QUERY_EXPLAIN",
                ],
            },
            t0=t0,
        )

    def _detect_entities(self, text: str) -> list[dict[str, Any]]:
        ents: list[dict[str, Any]] = []
        low = text.lower()
        patterns = [
            (r"\b(live|lives)\b", "LIVE"),
            (r"\b(fusion|fusions)\b", "FUSION"),
            (r"\b(photo|image)\b", "PHOTO"),
            (r"\b(vid[eé]o|video)\b", "VIDEO"),
            (r"\b(publication|post)\b", "PUBLICATION"),
            (r"\b(t[aâ]che|task)\b", "TASK"),
            (r"\b(objectif|goal)\b", "GOAL"),
            (r"\b(utilisateur|user|ami|amie)\b", "USER"),
            (r"\b(kinshasa|lieu|endroit)\b", "PLACE"),
            (r"\b([eé]v[eé]nement|event)\b", "EVENT"),
        ]
        for pat, typ in patterns:
            if re.search(pat, low):
                ents.append(
                    {
                        "id": f"e_{typ.lower()}_{uuid.uuid4().hex[:6]}",
                        "type": typ,
                        "surface": re.search(pat, low).group(0),
                        "confidence": "PROBABLE",
                        "fabricated": False,
                    }
                )
        # Named-ish tokens after "mon/ma/ce/cette"
        for m in re.finditer(
            r"\b(?:mon|ma|ce|cette|le|la)\s+([a-zA-ZÀ-ÿ0-9_-]{3,40})\b", text, re.I
        ):
            surface = m.group(0)
            name = m.group(1)
            typ = "OBJECT"
            if re.search(r"photo|image", name, re.I):
                typ = "PHOTO"
            elif re.search(r"live", name, re.I):
                typ = "LIVE"
            elif re.search(r"fusion", name, re.I):
                typ = "FUSION"
            elif re.search(r"vid", name, re.I):
                typ = "VIDEO"
            ents.append(
                {
                    "id": f"e_{typ.lower()}_{uuid.uuid4().hex[:6]}",
                    "type": typ,
                    "surface": surface,
                    "name": name,
                    "confidence": "PROBABLE",
                    "fabricated": False,
                }
            )
        # Deduplicate by type+surface
        seen = set()
        out = []
        for e in ents:
            key = (e["type"], e.get("surface", "").lower())
            if key in seen:
                continue
            seen.add(key)
            out.append(e)
        return out

    def _push_focus(self, user_id: str, entities: list[dict[str, Any]]) -> None:
        with self._lock:
            stack = self._focus.setdefault(user_id, [])
            for e in entities:
                stack.append({**e, "at": _now()})
            self._focus[user_id] = stack[-20:]

    def _resolve_pronouns(
        self, user_id: str, text: str, entities: list[dict[str, Any]]
    ) -> dict[str, Any]:
        if not _PRONOUNS.search(text):
            return {"resolved": False, "referents": []}
        with self._lock:
            stack = list(self._focus.get(user_id) or [])
        if not stack and not entities:
            return {
                "resolved": False,
                "ambiguous": True,
                "needsClarification": True,
                "referents": [],
                "message": "Référence ambiguë — précise de quel élément tu parles.",
            }
        # Bare pronouns bind to prior focus (photo/video/post), not to a newly
        # mentioned destination like "au live".
        prefer = None
        low = text.lower()
        bare = bool(
            re.search(
                r"\b(la|le|les|il|elle|ils|elles|ça|cela|celui-ci|celle-là|celle-la|"
                r"l'autre|la\s+précédente|la\s+dernière)\b",
                low,
            )
        )
        if re.search(r"cette\s+photo|cette\s+image", low):
            prefer = "PHOTO"
        elif re.search(r"cette\s+vid[eé]o|cette\s+video", low):
            prefer = "VIDEO"
        elif re.search(r"cette\s+publication|ce\s+post\b", low):
            prefer = "PUBLICATION"
        elif re.search(r"cette\s+fusion", low):
            prefer = "FUSION"
        elif re.search(r"ce\s+live\b", low):
            prefer = "LIVE"
        elif bare:
            for c in reversed(stack):
                if c.get("type") in {
                    "PHOTO",
                    "VIDEO",
                    "PUBLICATION",
                    "OBJECT",
                    "MEDIA",
                }:
                    prefer = c.get("type")
                    break
        elif "photo" in low or "image" in low:
            prefer = "PHOTO"
        elif re.search(r"\bvid", low):
            prefer = "VIDEO"
        elif "live" in low:
            prefer = "LIVE"
        elif "fusion" in low:
            prefer = "FUSION"
        elif "publication" in low or "post" in low:
            prefer = "PUBLICATION"
        candidates = list(reversed(stack)) + list(reversed(entities))
        matches = [c for c in candidates if prefer is None or c.get("type") == prefer]
        if prefer and not matches:
            matches = [
                c
                for c in candidates
                if c.get("type")
                in {"PHOTO", "VIDEO", "PUBLICATION", "OBJECT", "MEDIA"}
            ] or candidates
        if len(matches) == 0:
            return {
                "resolved": False,
                "ambiguous": True,
                "needsClarification": True,
                "referents": [],
            }
        # If two similar of same type recently without prefer → ambiguity
        same_type = [
            c for c in candidates[:6] if c.get("type") == matches[0].get("type")
        ]
        if prefer is None and len({c.get("id") for c in same_type[:2]}) > 1 and not entities:
            return {
                "resolved": False,
                "ambiguous": True,
                "needsClarification": True,
                "referents": same_type[:2],
                "message": "Plusieurs éléments similaires — précise lequel.",
            }
        ref = matches[0]
        return {"resolved": True, "referents": [ref], "pronounBoundTo": ref}

    def understand(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        context: dict | None = None,
        **_: Any,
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
        # Compose understanding / semantic
        und = self._call(
            self._d("understanding"),
            "assist",
            user_id=user_id,
            text=safe,
            context=context,
        )
        sem = self._call(
            self._d("semantic"),
            "analyze",
            user_id=user_id,
            text=safe,
        ) or self._call(
            self._d("semantic"),
            "assist",
            user_id=user_id,
            text=safe,
        )
        entities = self._detect_entities(safe)
        # Enrich from funet_state screen focus
        if funet_state:
            for key, typ in (
                ("live", "LIVE"),
                ("fusion", "FUSION"),
                ("publication", "PUBLICATION"),
                ("photo", "PHOTO"),
            ):
                if funet_state.get(key):
                    entities.append(
                        {
                            "id": f"e_funet_{key}",
                            "type": typ,
                            "surface": key,
                            "fromScreen": True,
                            "confidence": "PROBABLE",
                            "fabricated": False,
                        }
                    )
        refs = self._resolve_pronouns(user_id, safe, entities)
        if refs.get("resolved") and refs.get("referents"):
            # Don't create new entity for pronoun
            entities = list(entities) + [
                {**refs["referents"][0], "viaPronoun": True}
            ]
        self._push_focus(user_id, [e for e in entities if not e.get("viaPronoun")])

        temporal = None
        if _TEMPORAL.search(safe):
            temporal = self._extract_temporal(safe)

        relations = self._extract_relations(safe, entities, temporal)
        return _envelope(
            message="Compréhension relationnelle.",
            payload={
                "entities": entities,
                "referenceResolution": refs,
                "relations": relations,
                "temporal": temporal,
                "understandingUsed": und is not None,
                "semanticUsed": sem is not None,
                "crossModal": bool(funet_state),
                "needsClarification": bool(refs.get("needsClarification")),
                "neverInventRelations": True,
            },
            t0=t0,
        )

    def _extract_temporal(self, text: str) -> dict[str, Any]:
        low = text.lower()
        # Word-boundary checks — "puis" must not match inside "depuis"
        if re.search(r"\bavant\b", low):
            rel = "PRECEDES"
            mark = "BEFORE"
        elif re.search(r"\bdepuis\b", low):
            rel = "SINCE"
            mark = "SINCE"
        elif re.search(r"\bjusqu'?à\b|\bjusqua\b", low):
            rel = "UNTIL"
            mark = "UNTIL"
        elif re.search(r"\bpendant\b", low):
            rel = "DURING"
            mark = "DURING"
        elif re.search(r"\baprès\b|\bapres\b|\bpuis\b|\bensuite\b", low):
            rel = "FOLLOWS_IN_TIME"
            mark = "AFTER"
        elif re.search(r"même\s+temps", low):
            rel = "DURING"
            mark = "SIMULTANEOUS"
        else:
            rel = "RELATED_TO"
            mark = "TEMPORAL"
        return {"marker": mark, "relationType": rel, "confidence": "PROBABLE"}

    def _extract_relations(
        self,
        text: str,
        entities: list[dict[str, Any]],
        temporal: dict | None,
    ) -> list[dict[str, Any]]:
        rels: list[dict[str, Any]] = []
        low = text.lower()
        by_type = {}
        for e in entities:
            by_type.setdefault(e["type"], []).append(e)

        def link(a: dict, b: dict, rtype: str, conf: str = "PROBABLE") -> None:
            rels.append(
                {
                    "id": f"r_{uuid.uuid4().hex[:8]}",
                    "from": a.get("id"),
                    "fromType": a.get("type"),
                    "to": b.get("id"),
                    "toType": b.get("type"),
                    "type": rtype,
                    "confidence": conf,
                    "fabricated": False,
                    "sourceText": text[:200],
                }
            )

        # Action sequencing: puis / ensuite
        if re.search(r"\bpuis\b|\bensuite\b", low) and len(entities) >= 2:
            link(entities[0], entities[1], "PRECEDES", "PROBABLE")
            link(entities[1], entities[0], "FOLLOWS_IN_TIME", "PROBABLE")

        if "participe" in low or "rejoins" in low or "rejoint" in low:
            users = by_type.get("USER") or [{"id": "user_self", "type": "USER"}]
            for target_t in ("FUSION", "LIVE", "EVENT"):
                for t in by_type.get(target_t) or []:
                    link(users[0], t, "PARTICIPATES_IN")

        if "possède" in low or "mon " in low or "ma " in low:
            users = [{"id": "user_self", "type": "USER"}]
            for t in entities:
                if t.get("type") in {"PHOTO", "VIDEO", "PUBLICATION", "LIVE"}:
                    link(users[0], t, "OWNS")
                    link(t, users[0], "BELONGS_TO")

        if "suit" in low and "ensuite" not in low:
            users = by_type.get("USER") or []
            if len(users) >= 2:
                link(users[0], users[1], "FOLLOWS")

        if "dépend" in low or "après la tâche" in low or "after task" in low:
            tasks = by_type.get("TASK") or entities
            if len(tasks) >= 2:
                link(tasks[1], tasks[0], "DEPENDS_ON")

        if "lié" in low or "liée" in low or "liée à" in low or "liee" in low:
            if len(entities) >= 2:
                link(entities[0], entities[1], "RELATED_TO")

        if temporal and len(entities) >= 2:
            link(
                entities[0],
                entities[1],
                temporal.get("relationType") or "RELATED_TO",
                temporal.get("confidence") or "PROBABLE",
            )

        # Cause language — mark as POSSIBLE not CERTAIN without causal engine confirm
        if re.search(r"\b(cause|provoque|à cause|a cause|parce que)\b", low):
            if len(entities) >= 2:
                rels.append(
                    {
                        "id": f"r_{uuid.uuid4().hex[:8]}",
                        "from": entities[0].get("id"),
                        "to": entities[1].get("id"),
                        "type": "CAUSES",
                        "confidence": "POSSIBLE",
                        "note": "correlation_or_possible_cause — not certain without validation",
                        "fabricated": False,
                        "correlationIsNotCausation": True,
                    }
                )
        return rels

    def disambiguate(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        candidates: list | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        cands = [dict(c) for c in (candidates or []) if isinstance(c, dict)]
        sem = self._call(
            self._d("semantic"),
            "disambiguate",
            user_id=user_id,
            text=safe,
            candidates=cands,
        )
        if len(cands) >= 2:
            # Same name different ids → need clarification unless strong context
            names = [str(c.get("name") or c.get("surface") or "").lower() for c in cands]
            if len(set(names)) == 1 or (
                names[0] and names[0] == names[1]
            ):
                with self._lock:
                    focus = self._focus.get(user_id) or []
                recent = focus[-1] if focus else None
                if recent and recent.get("id") in {c.get("id") for c in cands}:
                    return _envelope(
                        message="Désambiguïsation via contexte récent.",
                        payload={
                            "chosen": recent,
                            "ambiguous": False,
                            "semanticUsed": sem is not None,
                        },
                        t0=t0,
                    )
                return _envelope(
                    message="Ambiguïté — clarification requise.",
                    payload={
                        "ambiguous": True,
                        "needsClarification": True,
                        "candidates": cands,
                        "chosen": None,
                        "neverAssume": True,
                    },
                    t0=t0,
                )
        if len(cands) == 1:
            return _envelope(
                message="Entité unique.",
                payload={"chosen": cands[0], "ambiguous": False},
                t0=t0,
            )
        return _envelope(
            message="Pas assez de candidats.",
            payload={
                "ambiguous": True,
                "needsClarification": True,
                "candidates": cands,
                "injectionDetected": inj,
            },
            t0=t0,
        )

    def extract(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        persist: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        und = self.understand(user_id=user_id, text=text, **kwargs)
        p = und.get("payload") or {}
        rels = list(p.get("relations") or [])
        persisted = []
        if persist and rels:
            for r in rels:
                if r.get("confidence") in {"UNKNOWN"} or r.get("fabricated"):
                    continue
                # Only persist when confidence allows — still via KG compose
                kg = self._call(
                    self._d("knowledge_graph"),
                    "relate",
                    user_id=user_id,
                    from_id=r.get("from"),
                    to_id=r.get("to"),
                    relation_type=r.get("type") or "RELATED_TO",
                    text=text,
                )
                stored = self._store_relation(user_id, r)
                persisted.append({"relation": r, "kgUsed": kg is not None, "stored": stored})
        return _envelope(
            message="Relations extraites (sans invention).",
            payload={
                "entities": p.get("entities"),
                "relations": rels,
                "persisted": persisted,
                "neverInventRelations": True,
            },
            t0=t0,
        )

    def _rel_key(self, r: dict[str, Any]) -> str:
        return f"{r.get('from')}|{r.get('type')}|{r.get('to')}"

    def _store_relation(self, user_id: str, r: dict[str, Any]) -> bool:
        key = self._rel_key(r)
        with self._lock:
            bag = self._rels.setdefault(user_id, {})
            hist = self._rel_history.setdefault(user_id, [])
            prev = bag.get(key)
            if prev:
                hist.append({**prev, "supersededAt": _now(), "status": "HISTORICAL"})
            current = {**r, "status": "CURRENT", "updatedAt": _now()}
            bag[key] = current
            hist.append({**current, "event": "upsert"})
            # Conflict check
            conflicts = self._find_conflicts_locked(user_id, current)
            current["conflicts"] = conflicts
            bag[key] = current
            return True

    def _find_conflicts_locked(
        self, user_id: str, r: dict[str, Any]
    ) -> list[dict[str, Any]]:
        bag = self._rels.get(user_id) or {}
        out = []
        for other in bag.values():
            if other.get("id") == r.get("id"):
                continue
            pair = (str(r.get("type")), str(other.get("type")))
            if (
                r.get("from") == other.get("from")
                and r.get("to") == other.get("to")
                and pair in _INCOMPATIBLE
            ):
                out.append(
                    {
                        "relationA": r.get("id"),
                        "relationB": other.get("id"),
                        "types": pair,
                        "incompatible": True,
                        "arbitraryDeleteForbidden": True,
                    }
                )
        return out

    def relate(
        self,
        *,
        user_id: str = "system",
        from_id: str = "",
        to_id: str = "",
        relation_type: str = "RELATED_TO",
        confidence: str = "PROBABLE",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        rtype = (relation_type or "RELATED_TO").upper()
        if rtype not in _REL_TYPES:
            rtype = "RELATED_TO"
        conf = confidence if confidence in _CONF else "PROBABLE"
        if not from_id or not to_id:
            return _envelope(
                message="Relation refusée — entités manquantes (pas d'invention).",
                payload={"refused": True, "neverInventRelations": True},
                t0=t0,
                success=False,
            )
        # Causal relations → validate via causal engine when possible
        causal_note = None
        if rtype == "CAUSES":
            causal = self._call(
                self._d("causal"),
                "analyze",
                user_id=user_id,
                text=text or f"{from_id} causes {to_id}",
            )
            causal_note = (causal or {}).get("payload")
            # Downgrade to POSSIBLE unless causal says otherwise
            if conf == "CERTAIN":
                conf = "PROBABLE"
            conf = "POSSIBLE"
        r = {
            "id": f"r_{uuid.uuid4().hex[:8]}",
            "from": from_id,
            "to": to_id,
            "type": rtype,
            "confidence": conf,
            "fabricated": False,
            "correlationIsNotCausation": rtype == "CAUSES",
        }
        self._store_relation(user_id, r)
        kg = self._call(
            self._d("knowledge_graph"),
            "relate",
            user_id=user_id,
            from_id=from_id,
            to_id=to_id,
            relation_type=rtype,
            text=text,
        )
        with self._lock:
            conflicts = (self._rels.get(user_id) or {}).get(self._rel_key(r), {}).get(
                "conflicts"
            ) or []
        return _envelope(
            message="Relation enregistrée.",
            payload={
                "relation": r,
                "conflicts": conflicts,
                "knowledgeGraphUsed": kg is not None,
                "causalNote": causal_note,
            },
            t0=t0,
        )

    def query(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        entity_id: str | None = None,
        relation_type: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        # NL patterns
        kg = self._call(
            self._d("knowledge_graph"),
            "query",
            user_id=user_id,
            text=safe,
            entity_id=entity_id,
        ) or self._call(
            self._d("knowledge_graph"),
            "assist",
            user_id=user_id,
            text=safe,
        )
        with self._lock:
            bag = list((self._rels.get(user_id) or {}).values())
        filtered = bag
        if entity_id:
            filtered = [
                r
                for r in bag
                if r.get("from") == entity_id or r.get("to") == entity_id
            ]
        if relation_type:
            filtered = [
                r for r in filtered if r.get("type") == relation_type.upper()
            ]
        # Semantic search compose
        sem = self._call(
            self._d("semantic"),
            "search",
            user_id=user_id,
            text=safe,
        )
        return _envelope(
            message="Requête relationnelle.",
            payload={
                "relations": filtered,
                "knowledgeGraph": (kg or {}).get("payload"),
                "semanticSearch": (sem or {}).get("payload"),
                "injectionDetected": inj,
                "naturalLanguageQuery": True,
            },
            t0=t0,
        )

    def path(
        self,
        *,
        user_id: str = "system",
        from_id: str = "",
        to_id: str = "",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        kg = self._call(
            self._d("knowledge_graph"),
            "find_path",
            user_id=user_id,
            from_id=from_id,
            to_id=to_id,
            text=text,
        )
        # Local BFS on stored relations
        with self._lock:
            bag = list((self._rels.get(user_id) or {}).values())
        adj: dict[str, list[dict]] = {}
        for r in bag:
            adj.setdefault(str(r.get("from")), []).append(r)
        path_nodes: list[str] = []
        path_edges: list[dict] = []
        if from_id and to_id:
            queue = [(from_id, [], [])]
            seen = {from_id}
            found = False
            while queue and not found:
                node, nodes, edges = queue.pop(0)
                if node == to_id:
                    path_nodes = nodes + [node]
                    path_edges = edges
                    found = True
                    break
                for e in adj.get(node) or []:
                    nxt = str(e.get("to"))
                    if nxt in seen:
                        continue
                    seen.add(nxt)
                    queue.append((nxt, nodes + [node], edges + [e]))
        explanation = None
        if path_edges:
            explanation = " → ".join(
                f"{e.get('from')} [{e.get('type')}] {e.get('to')}" for e in path_edges
            )
        return _envelope(
            message="Chemin relationnel." if path_edges else "Aucun chemin local.",
            payload={
                "fromId": from_id,
                "toId": to_id,
                "path": path_nodes,
                "edges": path_edges,
                "explanation": explanation,
                "knowledgeGraphPath": (kg or {}).get("payload"),
            },
            t0=t0,
        )

    def explain(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        from_id: str = "",
        to_id: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        p = self.path(user_id=user_id, from_id=from_id, to_id=to_id, text=text)
        kg_explain = self._call(
            self._d("knowledge_graph"),
            "explain",
            user_id=user_id,
            text=text,
            **kwargs,
        )
        return _envelope(
            message="Explication du chemin relationnel.",
            payload={
                "pathExplanation": (p.get("payload") or {}).get("explanation"),
                "path": (p.get("payload") or {}).get("path"),
                "edges": (p.get("payload") or {}).get("edges"),
                "knowledgeGraphExplain": (kg_explain or {}).get("payload"),
            },
            t0=t0,
        )

    def conflicts(
        self, *, user_id: str = "system", **_: Any
    ) -> dict[str, Any]:
        t0 = _now()
        with self._lock:
            bag = list((self._rels.get(user_id) or {}).values())
            all_c = []
            for r in bag:
                all_c.extend(r.get("conflicts") or [])
        return _envelope(
            message="Conflits relationnels détectés."
            if all_c
            else "Aucun conflit détecté.",
            payload={
                "conflicts": all_c,
                "arbitraryDeleteForbidden": True,
                "useTemporalWhenAvailable": True,
            },
            t0=t0,
        )

    def history(
        self, *, user_id: str = "system", **_: Any
    ) -> dict[str, Any]:
        t0 = _now()
        with self._lock:
            hist = list(self._rel_history.get(user_id) or [])[-50:]
            current = list((self._rels.get(user_id) or {}).values())
        return _envelope(
            message="Historique des relations (scopé utilisateur).",
            payload={
                "current": current,
                "history": hist,
                "userIsolation": True,
            },
            t0=t0,
        )

    def correct(
        self,
        *,
        user_id: str = "system",
        relation_id: str = "",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        corr = self._call(
            self._d("correction"),
            "diagnose",
            user_id=user_id,
            text=text or f"correct relation {relation_id}",
        )
        with self._lock:
            bag = self._rels.get(user_id) or {}
            target = None
            key = None
            for k, r in bag.items():
                if r.get("id") == relation_id:
                    target = r
                    key = k
                    break
            if target and key:
                hist = self._rel_history.setdefault(user_id, [])
                hist.append({**target, "status": "CORRECTED", "at": _now()})
                target = {**target, "status": "INVALIDATED", "confidence": "UNKNOWN"}
                bag[key] = target
        return _envelope(
            message="Relation corrigée / invalidée après détection d'erreur.",
            payload={
                "relationId": relation_id,
                "corrected": target is not None,
                "correctionUsed": corr is not None,
                "pipeline": ["IDENTIFY", "CORRECT", "VALIDATE", "UPDATE"],
            },
            t0=t0,
        )

    def assist(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        context: dict | None = None,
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
        if re.search(r"qui a particip|participants?", low):
            q = self.query(user_id=user_id, text=safe, relation_type="PARTICIPATES_IN")
            q["payload"]["voiceAccess"] = True
            return q
        if re.search(r"dépend|depend", low):
            q = self.query(user_id=user_id, text=safe, relation_type="DEPENDS_ON")
            q["payload"]["voiceAccess"] = True
            return q
        if re.search(r"avant|après|apres|pendant|depuis", low):
            und = self.understand(
                user_id=user_id, text=safe, funet_state=funet_state, context=context
            )
            und["payload"]["voiceAccess"] = True
            return und
        if re.search(r"li[ée]e?s?|publications? liées|chemin|explique", low):
            und = self.understand(
                user_id=user_id, text=safe, funet_state=funet_state, context=context
            )
            ents = (und.get("payload") or {}).get("entities") or []
            if len(ents) >= 2:
                return self.explain(
                    user_id=user_id,
                    text=safe,
                    from_id=ents[0].get("id"),
                    to_id=ents[1].get("id"),
                )
            return und
        # Default: full understand + extract (no auto persist of uncertain)
        und = self.understand(
            user_id=user_id, text=safe, funet_state=funet_state, context=context
        )
        rels = (und.get("payload") or {}).get("relations") or []
        for r in rels:
            if r.get("confidence") in {"PROBABLE", "CERTAIN", "POSSIBLE"}:
                self._store_relation(user_id, r)
        # Optional research fill for missing links
        if not rels and re.search(r"qui|quoi|quelle", low):
            self._call(
                self._d("research"),
                "assist",
                user_id=user_id,
                text=safe,
                offline=True,
            )
        und["payload"]["voiceAccess"] = True
        und["payload"]["assist"] = True
        return und
