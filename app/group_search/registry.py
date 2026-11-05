"""OMNI Recherche coordinates a local investigation.

Each specialty has one job: read supplied sources, judge freshness, compare,
verify, remember with permission, or assemble only what was confirmed.
No specialty opens the web connector or fills a missing fact.
"""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.runtime import AgentTask
from app.agent_ecosystem.super_agents import OmniSearchAgent
from app.group_brain.registry import knowledge_source_evaluator
from app.group_funet.work import fake_news_cross_referencer

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]
_NOTES: dict[str, list[dict[str, Any]]] = {}
_CURRENT = ("actualité", "actualite", "aujourd", "récent", "recent", "détail", "detail", "approfond")
_SENSITIVE = ("supprime", "publie", "envoie", "paie")


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body["models_called"] = False
    body["kernel_called"] = False
    body["invented"] = False
    body["fetched"] = False
    body["web_connected"] = False
    return "COMPLETED", body


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text") or payload.get("claim") or ""
    return value if isinstance(value, str) else ""


def _rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in payload.get("sources") or []:
        if isinstance(item, str) and item.strip():
            rows.append({"name": item.strip(), "text": item.strip(), "date": "", "official": False, "important": False, "subject": ""})
            continue
        if not isinstance(item, dict):
            continue
        name = item.get("name") if isinstance(item.get("name"), str) else ""
        text = item.get("text") if isinstance(item.get("text"), str) else name
        if not name and not text:
            continue
        rows.append({
            "name": name or text,
            "text": text,
            "date": item.get("date") if isinstance(item.get("date"), str) else "",
            "official": item.get("official") is True,
            "important": item.get("important") is True,
            "subject": item.get("subject") if isinstance(item.get("subject"), str) else "",
            "author": item.get("author") if isinstance(item.get("author"), str) else "",
            "year": item.get("year") if isinstance(item.get("year"), int) and not isinstance(item.get("year"), bool) else None,
        })
    return rows


def _stale(row: dict[str, Any], as_of: str) -> bool:
    date = str(row.get("date") or "")
    return bool(as_of and date and date < as_of)


def search_realtime(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    closed = OmniSearchAgent(None).handle(AgentTask(agent_id="omni_search", objective=_text(payload) or "recherche", context={}))
    rows = _rows(payload)
    return _done({
        "items": [{"name": row["name"], "text": row["text"], "date": row["date"]} for row in rows],
        "consulted": bool(rows),
        "connector_consulted": closed["result"]["consulted"],
        "unavailable": not rows,
    })


def search_deep(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lowered = _text(payload).lower()
    deep = payload.get("depth") == "deep" or any(token in lowered for token in ("détail", "detail", "approfond"))
    rows = _rows(payload)
    ordered = [row for row in rows if row["important"]] + [row for row in rows if not row["important"]]
    paused = payload.get("stopped") is True and payload.get("resume") is not True
    return _done({
        "depth": "deep" if deep else "quick",
        "items": [{"name": row["name"], "important": row["important"]} for row in ordered],
        "kept_important": sum(1 for row in ordered if row["important"]),
        "resumed": payload.get("resume") is True,
        "continued": not paused,
    })


def search_speed(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    queries: list[str] = []
    for item in payload.get("queries") or []:
        if isinstance(item, str) and item.strip() and item not in seen:
            seen.add(item)
            queries.append(item)
    supplied = [item for item in payload.get("queries") or [] if isinstance(item, str)]
    before = payload.get("before_ms")
    after = payload.get("after_ms")
    ratio = None
    if isinstance(before, (int, float)) and not isinstance(before, bool) and isinstance(after, (int, float)) and not isinstance(after, bool) and float(after) > 0:
        ratio = float(before) / float(after)
    return _done({
        "queries": queries,
        "repeated": len(supplied) - len(queries),
        "ratio": ratio,
        "parallel_started": False,
        "checks_skipped": False,
        "speed_claimed": False,
        "measured": False,
    })


def search_sources(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    query = _text(payload).lower()
    tokens = [token for token in query.split() if len(token) > 2]
    found = []
    for item in payload.get("catalog") or []:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        haystack = f"{item.get('name', '')} {item.get('topic', '')}".lower()
        if not tokens or any(token in haystack for token in tokens):
            found.append(item["name"])
    return _done({"discovered": found, "crawled": False})


def search_reliability(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rows = _rows(payload)
    rated = knowledge_source_evaluator({"sources": [{"name": row["name"], "official": row["official"], "author": row["author"], "date": row["date"], "year": row["year"]} for row in rows]})[1]
    as_of = str(payload.get("as_of") or "")
    freshness = []
    for row in rows:
        stale = _stale(row, as_of)
        dated = bool(row["date"])
        freshness.append({
            "name": row["name"],
            "stale": stale,
            "dated": dated,
            "presented_as_current": dated and not stale,
        })
    return _done({
        "ratings": rated.get("ratings"),
        "freshness": freshness,
        "presented_as_current": bool(freshness) and all(item["presented_as_current"] for item in freshness),
        "searched": False,
    })


def search_facts(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    claim = str(payload.get("claim") or _text(payload)).strip()
    sources = [row["text"] for row in _rows(payload)]
    checked = fake_news_cross_referencer({"claim": claim, "sources": sources})[1]
    return _done({
        "supported": checked.get("supported") is True,
        "confirmed": checked.get("supported") is True and bool(sources),
        "searched": False,
        "official_source_fetched": False,
    })


def search_compare(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    grouped: dict[str, set[str]] = {}
    for row in _rows(payload):
        key = row["subject"] or row["name"]
        grouped.setdefault(key, set()).add(row["text"])
    conflicts = [key for key, values in grouped.items() if len(values) > 1]
    required = [item for item in payload.get("required") or [] if isinstance(item, str)]
    present = {row["name"] for row in _rows(payload)}
    missing = [item for item in required if item not in present]
    return _done({"contradiction": bool(conflicts), "conflicts": conflicts, "missing": missing})


def search_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    lowered = text.lower()
    simple = lowered.strip() in {"bonjour", "salut", "merci"}
    needed = not simple and any(token in lowered for token in _CURRENT)
    sensitive = any(token in lowered for token in _SENSITIVE)
    deep = any(token in lowered for token in ("détail", "detail", "approfond"))
    return _done({
        "search_needed": needed,
        "depth": "deep" if needed and deep else "quick",
        "sensitive": sensitive,
        "hold": sensitive,
        "executed": False,
    })


_NOTES_KEY = "cognitive_super_core.search_notes"


def _notes_port() -> Any:
    from app.cognitive_super_core.memory_hub import central_port

    return central_port()


def _load_notes(user_id: str) -> None:
    if user_id in _NOTES:
        return
    raw = _notes_port().recall(user_id, _NOTES_KEY)
    if isinstance(raw, list):
        _NOTES[user_id] = [item for item in raw if isinstance(item, dict)]


def _save_notes(user_id: str) -> None:
    port = _notes_port()
    notes = _NOTES.get(user_id) or []
    if notes:
        port.remember(user_id, _NOTES_KEY, notes)
        return
    forget = getattr(port, "forget_key", None)
    if callable(forget):
        forget(user_id, _NOTES_KEY)


def clear_search_notes(user_id: str, content: str = "") -> dict[str, Any]:
    _load_notes(user_id)
    notes = list(_NOTES.get(user_id, []))
    if content:
        kept = [
            note
            for note in notes
            if content not in str(note.get("query") or "") and content not in str(note.get("sources") or "")
        ]
    else:
        kept = []
    if kept:
        _NOTES[user_id] = kept
    else:
        _NOTES.pop(user_id, None)
    remaining = str(_NOTES.get(user_id, []))
    _save_notes(user_id)
    return {
        "removed": len(notes) - len(kept),
        "remaining": len(_NOTES.get(user_id, [])),
        "verified": content not in remaining if content else user_id not in _NOTES,
        "other_users": [key for key in _NOTES if key != user_id],
    }


def search_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = payload.get("user_id") if isinstance(payload.get("user_id"), str) else ""
    if payload.get("authorized") is not True or not user_id:
        return "BLOCKED", {
            "stored": False,
            "notes": [],
            "leaked": False,
            "disk_touched": False,
            "reason": "permission_required",
            "models_called": False,
            "kernel_called": False,
            "invented": False,
            "fetched": False,
            "web_connected": False,
        }
    _load_notes(user_id)
    note = {"query": _text(payload), "sources": [row["name"] for row in _rows(payload)]}
    if note["query"] or note["sources"]:
        _NOTES.setdefault(user_id, []).append(note)
        _save_notes(user_id)
    own = list(_NOTES.get(user_id, []))
    return _done({"stored": bool(note["query"] or note["sources"]), "notes": own, "leaked": False, "disk_touched": False, "user_id": user_id})


def search_synthesis(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    compared = search_compare(payload)[1]
    facts = search_facts(payload)[1]
    fresh = search_reliability(payload)[1]
    claim = str(payload.get("claim") or _text(payload)).strip()
    if compared.get("contradiction") is True:
        text = "Les sources fournies se contredisent."
        confirmed = False
        current = False
    elif facts.get("supported") is not True:
        text = "Je ne peux pas confirmer cette information."
        confirmed = False
        current = False
    else:
        text = claim
        confirmed = True
        current = fresh.get("presented_as_current") is True
        if not current:
            text = f"{claim} Cette information n'est pas présentée comme actuelle."
    return _done({
        "text": text,
        "confirmed": confirmed,
        "presented_as_current": current,
        "agents_launched": False,
        "executed": False,
    })


def investigate(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    if data.get("stopped") is True and data.get("resume") is not True:
        body = {"pipeline_finished": False, "continued": False, "executed": False, "agents_launched": False, "searched_online": False}
        status = "COMPLETED"
    else:
        context = search_context(data)[1]
        if context.get("hold") is True or context.get("search_needed") is not True:
            body = {
                "search_needed": context.get("search_needed"),
                "hold": context.get("hold"),
                "answer": "",
                "confirmed": False,
                "pipeline_finished": True,
                "continued": False,
                "executed": False,
                "agents_launched": False,
                "searched_online": False,
            }
            status = "COMPLETED"
        else:
            speed = search_speed(data)[1]
            found = search_realtime(data)[1]
            compared = search_compare(data)[1]
            synth = search_synthesis(data)[1]
            remembered = search_memory(data)
            body = {
                "search_needed": True,
                "queries": speed.get("queries"),
                "repeated": speed.get("repeated"),
                "consulted": found.get("consulted"),
                "unavailable": found.get("unavailable"),
                "contradiction": compared.get("contradiction"),
                "answer": synth.get("text"),
                "confirmed": synth.get("confirmed"),
                "presented_as_current": synth.get("presented_as_current"),
                "stored": remembered[1].get("stored"),
                "pipeline_finished": True,
                "continued": False,
                "executed": False,
                "agents_launched": False,
                "searched_online": False,
                "speed_claimed": False,
            }
            status = "COMPLETED"
    body["invented"] = False
    body["fetched"] = False
    body["web_connected"] = False
    body["models_called"] = False
    body["kernel_called"] = False
    from app.common_intelligence import attach

    return attach("super_id", "omni_recherche", "investigate", status, body, data)


_HANDLERS: dict[str, Handler] = {
    "search_realtime": search_realtime,
    "search_deep": search_deep,
    "search_speed": search_speed,
    "search_sources": search_sources,
    "search_reliability": search_reliability,
    "search_facts": search_facts,
    "search_compare": search_compare,
    "search_context": search_context,
    "search_memory": search_memory,
    "search_synthesis": search_synthesis,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("omni_recherche", "OMNI Recherche", tuple(_HANDLERS)),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [{"super_id": super_id, "name": name, "agents": list(agents)} for super_id, name, agents in _SUPERS]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {"super_id": super_id, "agent_id": agent_id, "status": "FAILED", "result": {"reason": "unknown_agent"}, "external_execution": False}
    status, result = _HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
