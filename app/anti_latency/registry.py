"""Six anti-latency super-intelligences, ten specialists each.

They shorten a plan the caller already supplied. They do not enter the
kernel cycle, call a model, or share one user's cache with another.
"""

from __future__ import annotations

from time import monotonic
from typing import Any, Callable

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_COMPLEX = ("prépare", "prepare", "entièrement", "entierement", "plan", "mission", "analyse")
_SENSITIVE = ("supprime", "delete", "paie", "paye", "pay ", "envoie", "publie", "publish")
_PROTECTED = ("verif", "vérif", "permission", "trust", "secur", "sécur")
_UNAVAILABLE = frozenset({"search", "voice", "vision", "avatar", "creative", "azure", "llm_gateway", "model_router"})
_SKIP_TARGETS = frozenset({"azure", "search", "websocket"})
_CACHE: dict[str, dict[str, dict[str, Any]]] = {}


def reset_cache() -> None:
    _CACHE.clear()


def _tasks(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("tasks")
    if not isinstance(rows, list):
        return []
    return [item for item in rows if isinstance(item, dict) and isinstance(item.get("task_id"), str) and item["task_id"]]


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _rows(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value if isinstance(value, str) else ""


def _hard(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in _COMPLEX)


def _sensitive_text(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in _SENSITIVE)


def _protected(name: str) -> bool:
    lowered = name.lower()
    return any(token in lowered for token in _PROTECTED)


def _user(payload: dict[str, Any]) -> str:
    value = payload.get("user_id")
    return value.strip() if isinstance(value, str) else ""


def _order(tasks: list[dict[str, Any]]) -> tuple[list[str] | None, str]:
    ids = [task["task_id"] for task in tasks]
    known = set(ids)
    depends: dict[str, list[str]] = {}
    for task in tasks:
        parents = list(dict.fromkeys(item for item in task.get("depends_on") or [] if isinstance(item, str)))
        if any(parent not in known for parent in parents):
            return None, "missing_dependency"
        depends[task["task_id"]] = parents
    pending = {task_id: len(parents) for task_id, parents in depends.items()}
    ready = [task_id for task_id in ids if pending[task_id] == 0]
    ordered: list[str] = []
    while ready:
        current = ready.pop(0)
        ordered.append(current)
        for task_id, parents in depends.items():
            if current in parents:
                pending[task_id] -= 1
                if pending[task_id] == 0:
                    ready.append(task_id)
    if len(ordered) != len(ids):
        return None, "cycle"
    return ordered, ""


def _redundant_step_pruner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    kept: list[str] = []
    for step in _strings(payload.get("steps")):
        if _protected(step) or step not in seen:
            kept.append(step)
            seen.add(step)
    return "COMPLETED", {"steps": kept, "checks_removed": False}


def _depth_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    return "COMPLETED", {
        "passes": 2 if _hard(text) else 1,
        "path": "full" if _hard(text) else "short",
        "checks_skipped": False,
        "authorized_action": False,
    }


def _useless_branch_cutter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = []
    for branch in _rows(payload.get("branches")):
        name = branch.get("name") if isinstance(branch.get("name"), str) else ""
        status = branch.get("status") if isinstance(branch.get("status"), str) else ""
        if status in {"FAILED", "CANCELLED"} and not _protected(name):
            continue
        kept.append(branch)
    return "COMPLETED", {"branches": kept, "checks_removed": False}


def _intermediate_reuse(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    key = payload.get("key") if isinstance(payload.get("key"), str) else ""
    if not user_id or not key:
        return "BLOCKED", {"reused": False, "reason": "missing_scope"}
    for item in _rows(payload.get("results")):
        if item.get("user_id") == user_id and item.get("key") == key:
            return "COMPLETED", {"reused": True, "value": item.get("value"), "invented": False}
    return "COMPLETED", {"reused": False, "invented": False}


def _verification_keeper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = [step for step in _strings(payload.get("steps")) if _protected(step)]
    return "COMPLETED", {"kept": kept, "checks_removed": False}


def _early_answer_gate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    short = not _hard(text) and len(text) < 80
    return "COMPLETED", {"path": "short" if short else "full", "checks_skipped": False}


def _budget_cap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    requested = payload.get("passes")
    cap = 2 if _hard(_text(payload)) else 1
    passes = cap
    if isinstance(requested, int) and not isinstance(requested, bool) and 0 < requested < cap:
        passes = requested
    return "COMPLETED", {"passes": passes, "timeout_ms": 30000, "loop_started": False, "checks_skipped": False}


def _duplicate_evidence_folder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    kept: list[str] = []
    for item in _strings(payload.get("evidence")):
        if item not in seen:
            seen.add(item)
            kept.append(item)
    return "COMPLETED", {"evidence": kept, "invented": False}


def _reflection_limiter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    passes = payload.get("passes")
    used = passes if isinstance(passes, int) and not isinstance(passes, bool) and passes >= 0 else 0
    verdict = payload.get("verdict") if isinstance(payload.get("verdict"), str) else ""
    allow = bool(payload.get("should_correct")) or verdict in {"FAIL", "REVIEW"}
    return "COMPLETED", {
        "second_pass": allow and used < 2,
        "loop_started": False,
        "memory_revised": False,
    }


def _step_cost_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    total = 0.0
    counted = 0
    for step in _rows(payload.get("steps")):
        duration = step.get("duration_ms")
        if _number(duration) and float(duration) >= 0:
            total += float(duration)
            counted += 1
    return "COMPLETED", {"total_ms": total, "counted": counted, "gain_claimed": False}


def _relevant_filter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    tokens = [token.lower() for token in _text(payload).split() if token.strip()]
    kept = []
    for item in _rows(payload.get("memories")):
        if item.get("user_id") != user_id or item.get("sensitive") is True:
            continue
        content = item.get("content") if isinstance(item.get("content"), str) else ""
        if tokens and not any(token in content.lower() for token in tokens):
            continue
        kept.append(item)
    return "COMPLETED", {"memories": kept, "leaked": False, "disk_touched": False}


def _repeated_read_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    unique: list[str] = []
    duplicates = 0
    for key in _strings(payload.get("keys")):
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        unique.append(key)
    return "COMPLETED", {"keys": unique, "duplicates": duplicates, "disk_touched": False}


def _context_limiter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    limit = payload.get("limit")
    cap = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 8
    items = _strings(payload.get("items"))
    return "COMPLETED", {"items": items[:cap], "omitted": len(items) - len(items[:cap]), "deleted": False}


def _subject_index(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    index: dict[str, list[str]] = {}
    for item in _rows(payload.get("memories")):
        subject = item.get("subject") if isinstance(item.get("subject"), str) else ""
        memory_id = item.get("memory_id") if isinstance(item.get("memory_id"), str) else ""
        if subject and memory_id:
            index.setdefault(subject, []).append(memory_id)
    return "COMPLETED", {"index": index, "disk_touched": False}


def _user_partition(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in _rows(payload.get("memories")):
        user_id = item.get("user_id") if isinstance(item.get("user_id"), str) else ""
        memory_id = item.get("memory_id") if isinstance(item.get("memory_id"), str) else ""
        if user_id and memory_id:
            groups.setdefault(user_id, []).append(memory_id)
    return "COMPLETED", {"groups": groups, "mixed": False}


def _stale_marker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    as_of = payload.get("as_of") if isinstance(payload.get("as_of"), str) else ""
    fresh: list[str] = []
    stale: list[str] = []
    for item in _rows(payload.get("memories")):
        memory_id = item.get("memory_id") if isinstance(item.get("memory_id"), str) else ""
        timestamp = item.get("timestamp") if isinstance(item.get("timestamp"), str) else ""
        if not memory_id:
            continue
        if as_of and timestamp and timestamp > as_of:
            stale.append(memory_id)
        else:
            fresh.append(memory_id)
    return "COMPLETED", {"fresh": fresh, "stale": stale, "deleted": False}


def _sensitive_skip(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = [item for item in _rows(payload.get("memories")) if item.get("sensitive") is not True]
    return "COMPLETED", {"memories": kept, "remote_send": False}


def _empty_recall_short_circuit(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    memories = _rows(payload.get("memories"))
    return "COMPLETED", {"recall_performed": False, "further_reads": bool(memories), "disk_touched": False}


def _key_batch(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    keys: list[str] = []
    for key in _strings(payload.get("keys")):
        if key not in seen:
            seen.add(key)
            keys.append(key)
    return "COMPLETED", {"keys": keys, "reads": len(keys)}


def _working_set_size(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    limit = payload.get("limit")
    cap = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 4000
    size = 0
    for item in _rows(payload.get("memories")):
        content = item.get("content") if isinstance(item.get("content"), str) else ""
        size += len(content)
    return "COMPLETED", {"characters": size, "oversized": size > cap, "trimmed": False}


def _dependency_sorter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ordered, reason = _order(_tasks(payload))
    if ordered is None:
        return "BLOCKED", {"ordered": False, "reason": reason, "parallel_started": False}
    return "COMPLETED", {"order": ordered, "ordered": True, "parallel_started": False}


def _independent_grouper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _tasks(payload)
    ordered, reason = _order(tasks)
    if ordered is None:
        return "BLOCKED", {"grouped": False, "reason": reason, "parallel_started": False}
    by_id = {task["task_id"]: task for task in tasks}
    parallel = [task_id for task_id in ordered if not by_id[task_id].get("depends_on") and by_id[task_id].get("sensitive") is not True]
    serial = [task_id for task_id in ordered if task_id not in parallel]
    return "COMPLETED", {
        "parallel": parallel,
        "serial": serial,
        "parallel_started": False,
        "threads_started": False,
    }


def _serial_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _tasks(payload)
    ordered, reason = _order(tasks)
    if ordered is None:
        return "BLOCKED", {"safe": False, "reason": reason}
    position = {task_id: index for index, task_id in enumerate(ordered)}
    for task in tasks:
        for parent in task.get("depends_on") or []:
            if isinstance(parent, str) and position[task["task_id"]] <= position[parent]:
                return "BLOCKED", {"safe": False, "reason": "inverted"}
    return "COMPLETED", {"safe": True, "order": ordered}


def _delegation_skip(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    kept: list[dict[str, Any]] = []
    for task in _tasks(payload):
        agent_id = task.get("agent_id") if isinstance(task.get("agent_id"), str) else ""
        objective = task.get("objective") if isinstance(task.get("objective"), str) else ""
        identity = (agent_id, objective)
        if agent_id and objective and identity in seen:
            continue
        if agent_id and objective:
            seen.add(identity)
        kept.append(task)
    return "COMPLETED", {"tasks": kept, "parallel_started": False}


def _width_cap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    width = payload.get("width")
    cap = width if isinstance(width, int) and not isinstance(width, bool) and width > 0 else 4
    grouped = _independent_grouper(payload)
    if grouped[0] != "COMPLETED":
        return grouped
    parallel = list(grouped[1]["parallel"])
    return "COMPLETED", {
        "parallel": parallel[:cap],
        "queued": parallel[cap:],
        "serial": grouped[1]["serial"],
        "parallel_started": False,
    }


def _join_point(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    waits = []
    for task in _tasks(payload):
        parents = [item for item in task.get("depends_on") or [] if isinstance(item, str)]
        if len(parents) > 1:
            waits.append({"task_id": task["task_id"], "wait_for": parents})
    return "COMPLETED", {"joins": waits, "parallel_started": False}


def _failure_stop(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _tasks(payload)
    failed = {task["task_id"] for task in tasks if task.get("status") == "FAILED"}
    blocked = []
    for task in tasks:
        parents = [item for item in task.get("depends_on") or [] if isinstance(item, str)]
        if any(parent in failed for parent in parents):
            blocked.append(task["task_id"])
    return "COMPLETED", {"blocked": blocked, "run": False, "parallel_started": False}


def _permission_before_parallel(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _tasks(payload)
    held = [task["task_id"] for task in tasks if task.get("sensitive") is True or _sensitive_text(str(task.get("objective") or ""))]
    free = [task["task_id"] for task in tasks if task["task_id"] not in held and not task.get("depends_on")]
    return "COMPLETED", {
        "serial_permission": held,
        "parallel": free,
        "authorized_action": False,
        "parallel_started": False,
    }


def _parallel_plan(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    grouped = _independent_grouper(payload)
    if grouped[0] != "COMPLETED":
        return grouped
    return "COMPLETED", {**grouped[1], "applied_to_kernel": False}


def _critical_path(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _tasks(payload)
    ordered, reason = _order(tasks)
    if ordered is None:
        return "BLOCKED", {"computed": False, "reason": reason}
    by_id = {task["task_id"]: task for task in tasks}
    best: dict[str, float] = {}
    for task_id in ordered:
        duration = by_id[task_id].get("duration_ms")
        cost = float(duration) if _number(duration) and float(duration) >= 0 else 0.0
        parents = [item for item in by_id[task_id].get("depends_on") or [] if isinstance(item, str)]
        previous = max((best[parent] for parent in parents), default=0.0)
        best[task_id] = previous + cost
    return "COMPLETED", {"critical_ms": max(best.values(), default=0.0), "gain_claimed": False}


def _task_classifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload).lower()
    engine_id = "intent"
    if _hard(text):
        engine_id = "mission"
    elif any(token in text for token in ("souviens", "mémoire", "memoire")):
        engine_id = "memory"
    elif "permission" in text or _sensitive_text(text):
        engine_id = "permission"
    return "COMPLETED", {"engine_id": engine_id, "models_called": False, "azure_used": False}


def _local_first(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {"destination": "local", "cloud_connected": False, "azure_used": False}


def _privacy_gate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    private = payload.get("private") is True or any(token in _text(payload).lower() for token in ("privé", "prive", "confidentiel", "secret"))
    return "COMPLETED", {
        "destination": "local",
        "remote_send": False,
        "private": private,
        "azure_used": False,
    }


def _availability_filter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = [item for item in _strings(payload.get("candidates")) if item not in _UNAVAILABLE]
    removed = [item for item in _strings(payload.get("candidates")) if item in _UNAVAILABLE]
    return "COMPLETED", {"allowed": allowed, "removed": removed, "models_called": False}


def _latency_rank(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ranked = []
    for item in _rows(payload.get("candidates")):
        name = item.get("engine_id") if isinstance(item.get("engine_id"), str) else ""
        latency = item.get("latency_ms")
        if name and name not in _UNAVAILABLE and _number(latency) and float(latency) >= 0:
            ranked.append((float(latency), name))
    ranked.sort()
    return "COMPLETED", {
        "selected": ranked[0][1] if ranked else "local",
        "reason": "lowest_supplied_latency" if ranked else "none_fit",
        "models_called": False,
    }


def _cost_rank(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ranked = []
    for item in _rows(payload.get("candidates")):
        name = item.get("engine_id") if isinstance(item.get("engine_id"), str) else ""
        cost = item.get("cost")
        if name and name not in _UNAVAILABLE and _number(cost) and float(cost) >= 0:
            ranked.append((float(cost), name))
    ranked.sort()
    return "COMPLETED", {
        "selected": ranked[0][1] if ranked else "local",
        "reason": "lowest_supplied_cost" if ranked else "none_fit",
        "models_called": False,
    }


def _fallback_local(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    selected = payload.get("selected") if isinstance(payload.get("selected"), str) else ""
    if not selected or selected in _UNAVAILABLE:
        return "COMPLETED", {"selected": "local", "reason": "none_fit", "models_called": False, "azure_used": False}
    return "COMPLETED", {"selected": selected, "reason": "supplied", "models_called": False, "azure_used": False}


def _quality_floor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    floor = payload.get("floor")
    minimum = float(floor) if _number(floor) else 0.0
    kept = []
    for item in _rows(payload.get("candidates")):
        name = item.get("engine_id") if isinstance(item.get("engine_id"), str) else ""
        quality = item.get("quality")
        if name and name not in _UNAVAILABLE and _number(quality) and float(quality) >= minimum:
            kept.append(name)
    return "COMPLETED", {"allowed": kept, "selected": kept[0] if kept else "local", "models_called": False}


def _route_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if _sensitive_text(_text(payload)):
        return "BLOCKED", {"accelerated": False, "authorized_action": False, "models_called": False}
    return "COMPLETED", {"accelerated": False, "authorized_action": False, "models_called": False}


def _route_explain(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {
        "criteria": ["capability", "privacy", "quality", "availability", "cost_latency", "fallback"],
        "models_called": False,
        "azure_used": False,
    }


def _cache_entry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    user_id = _user(payload)
    key = payload.get("key") if isinstance(payload.get("key"), str) else ""
    if not user_id or not key:
        return "BLOCKED", {"stored": False, "reason": "missing_scope", "leaked": False}
    return None


def _read_own(user_id: str, key: str) -> dict[str, Any] | None:
    return _CACHE.get(user_id, {}).get(key)


def _deterministic_store(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    refused = _cache_entry(payload)
    if refused is not None:
        return refused
    if payload.get("deterministic") is not True:
        return "COMPLETED", {"stored": False, "reason": "not_deterministic", "disk_written": False}
    if payload.get("sensitive") is True and payload.get("cache_allowed") is not True:
        return "BLOCKED", {"stored": False, "reason": "sensitive", "disk_written": False}
    user_id = _user(payload)
    key = str(payload["key"])
    _CACHE.setdefault(user_id, {})[key] = {
        "value": payload.get("value"),
        "private": payload.get("private") is True,
        "version": payload.get("version") if isinstance(payload.get("version"), int) else 1,
        "stored_at": monotonic(),
        "user_id": user_id,
    }
    return "COMPLETED", {"stored": True, "disk_written": False, "leaked": False}


def _user_isolation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    key = payload.get("key") if isinstance(payload.get("key"), str) else ""
    if not user_id or not key:
        return "BLOCKED", {"hit": False, "leaked": False, "reason": "missing_scope"}
    entry = _read_own(user_id, key)
    return "COMPLETED", {
        "hit": entry is not None,
        "value": None if entry is None else entry["value"],
        "leaked": False,
    }


def _hit_lookup(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _user_isolation(payload)


def _stale_invalidate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    key = payload.get("key") if isinstance(payload.get("key"), str) else ""
    entry = _read_own(user_id, key) if user_id and key else None
    if entry is None:
        return "COMPLETED", {"hit": False, "invalidated": False, "leaked": False}
    version = payload.get("version")
    max_age = payload.get("max_age_ms")
    aged = _number(max_age) and (monotonic() - float(entry["stored_at"])) * 1000 > float(max_age)
    mismatched = isinstance(version, int) and not isinstance(version, bool) and version != entry["version"]
    if aged or mismatched:
        del _CACHE[user_id][key]
        return "COMPLETED", {"hit": False, "invalidated": True, "leaked": False}
    return "COMPLETED", {"hit": True, "value": entry["value"], "invalidated": False, "leaked": False}


def _private_tag(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _user_isolation(payload)


def _capacity_evict(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    if not user_id:
        return "BLOCKED", {"evicted": [], "reason": "missing_scope", "files_deleted": False}
    limit = payload.get("max_entries")
    cap = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 4
    bucket = _CACHE.get(user_id, {})
    ordered = sorted(bucket.items(), key=lambda item: float(item[1]["stored_at"]))
    evicted = [key for key, _entry in ordered[: max(0, len(ordered) - cap)]]
    for key in evicted:
        del bucket[key]
    return "COMPLETED", {"evicted": evicted, "kept": len(bucket), "files_deleted": False}


def _non_deterministic_refuse(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    payload = {**payload, "deterministic": False}
    return _deterministic_store(payload)


def _sensitive_refuse(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    payload = {**payload, "sensitive": True, "cache_allowed": False, "deterministic": True}
    return _deterministic_store(payload)


def _cache_stats(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    if not user_id:
        return "BLOCKED", {"reason": "missing_scope", "leaked": False}
    return "COMPLETED", {"entries": len(_CACHE.get(user_id, {})), "leaked": False, "disk_written": False}


def _clear_user(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = _user(payload)
    if not user_id:
        return "BLOCKED", {"cleared": False, "reason": "missing_scope"}
    removed = len(_CACHE.pop(user_id, {}))
    return "COMPLETED", {"cleared": removed, "files_deleted": False}


def purge_cached_text(user_id: str, text: str = "") -> dict[str, Any]:
    if not text:
        _status, body = _clear_user({"user_id": user_id})
        body["verified"] = user_id not in _CACHE
        body["leaked"] = False
        return body
    bucket = _CACHE.get(user_id, {})
    doomed = [key for key, value in bucket.items() if text in str(value)]
    for key in doomed:
        del bucket[key]
    if not bucket:
        _CACHE.pop(user_id, None)
    return {
        "cleared": len(doomed),
        "verified": text not in str(_CACHE.get(user_id, {})),
        "leaked": False,
        "files_deleted": False,
    }


def _calls(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in _rows(payload.get("calls")):
        target = item.get("target") if isinstance(item.get("target"), str) else ""
        if target:
            rows.append(item)
    return rows


def _duplicate_call_folder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    kept = []
    duplicates = 0
    for call in _calls(payload):
        body = call.get("body") if isinstance(call.get("body"), str) else ""
        identity = (str(call["target"]), body)
        if identity in seen:
            duplicates += 1
            continue
        seen.add(identity)
        kept.append(call)
    return "COMPLETED", {"calls": kept, "duplicates": duplicates, "connector_called": False}


def _wait_summer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    total = 0.0
    for call in _calls(payload):
        wait = call.get("wait_ms")
        if _number(wait) and float(wait) >= 0:
            total += float(wait)
    return "COMPLETED", {"wait_ms": total, "connector_called": False}


def _payload_sizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    limit = payload.get("limit")
    cap = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 4000
    size = 0
    for call in _calls(payload):
        body = call.get("body") if isinstance(call.get("body"), str) else ""
        size += len(body)
    return "COMPLETED", {"characters": size, "oversized": size > cap, "bytes_sent": False}


def _timeout_marker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    budget = payload.get("budget_ms")
    cap = float(budget) if _number(budget) and float(budget) >= 0 else 30000.0
    slow = []
    for call in _calls(payload):
        timeout = call.get("timeout_ms")
        if _number(timeout) and float(timeout) > cap:
            slow.append(call.get("target"))
    return "COMPLETED", {"slow": slow, "connector_called": False}


def _serial_blocker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    blocking = []
    for call in _calls(payload):
        parent = call.get("block_on") if isinstance(call.get("block_on"), str) else ""
        if parent:
            blocking.append({"target": call["target"], "block_on": parent})
    return "COMPLETED", {"blocking": blocking, "connector_called": False}


def _connector_skip(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = []
    skipped = []
    for call in _calls(payload):
        if str(call["target"]) in _SKIP_TARGETS:
            skipped.append(call["target"])
        else:
            kept.append(call)
    return "COMPLETED", {"calls": kept, "skipped": skipped, "connector_called": False}


def _batch_suggester(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, int] = {}
    for call in _calls(payload):
        groups[str(call["target"])] = groups.get(str(call["target"]), 0) + 1
    return "COMPLETED", {"batches": groups, "connector_called": False}


def _retry_cap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    excess = []
    for call in _calls(payload):
        retries = call.get("retries")
        if isinstance(retries, int) and not isinstance(retries, bool) and retries > 1:
            excess.append(call["target"])
    return "COMPLETED", {"excess": excess, "connector_called": False}


def _idle_gap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    stamps = []
    for call in _calls(payload):
        stamp = call.get("at_ms")
        if _number(stamp) and float(stamp) >= 0:
            stamps.append(float(stamp))
    stamps.sort()
    gaps = [stamps[index] - stamps[index - 1] for index in range(1, len(stamps))]
    return "COMPLETED", {"gaps_ms": gaps, "connector_called": False}


def _call_plan(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    folded = _duplicate_call_folder(payload)[1]["calls"]
    skipped = _connector_skip({"calls": folded})
    return "COMPLETED", {
        "calls": skipped[1]["calls"],
        "skipped": skipped[1]["skipped"],
        "connector_called": False,
        "bytes_sent": False,
    }


_HANDLERS: dict[str, Handler] = {
    "redundant_step_pruner": _redundant_step_pruner,
    "depth_selector": _depth_selector,
    "useless_branch_cutter": _useless_branch_cutter,
    "intermediate_reuse": _intermediate_reuse,
    "verification_keeper": _verification_keeper,
    "early_answer_gate": _early_answer_gate,
    "budget_cap": _budget_cap,
    "duplicate_evidence_folder": _duplicate_evidence_folder,
    "reflection_limiter": _reflection_limiter,
    "step_cost_estimator": _step_cost_estimator,
    "relevant_filter": _relevant_filter,
    "repeated_read_guard": _repeated_read_guard,
    "context_limiter": _context_limiter,
    "subject_index": _subject_index,
    "user_partition": _user_partition,
    "stale_marker": _stale_marker,
    "sensitive_skip": _sensitive_skip,
    "empty_recall_short_circuit": _empty_recall_short_circuit,
    "key_batch": _key_batch,
    "working_set_size": _working_set_size,
    "dependency_sorter": _dependency_sorter,
    "independent_grouper": _independent_grouper,
    "serial_guard": _serial_guard,
    "delegation_skip": _delegation_skip,
    "width_cap": _width_cap,
    "join_point": _join_point,
    "failure_stop": _failure_stop,
    "permission_before_parallel": _permission_before_parallel,
    "parallel_plan": _parallel_plan,
    "critical_path": _critical_path,
    "task_classifier": _task_classifier,
    "local_first": _local_first,
    "privacy_gate": _privacy_gate,
    "availability_filter": _availability_filter,
    "latency_rank": _latency_rank,
    "cost_rank": _cost_rank,
    "fallback_local": _fallback_local,
    "quality_floor": _quality_floor,
    "route_guard": _route_guard,
    "route_explain": _route_explain,
    "deterministic_store": _deterministic_store,
    "user_isolation": _user_isolation,
    "hit_lookup": _hit_lookup,
    "stale_invalidate": _stale_invalidate,
    "private_tag": _private_tag,
    "capacity_evict": _capacity_evict,
    "non_deterministic_refuse": _non_deterministic_refuse,
    "sensitive_refuse": _sensitive_refuse,
    "cache_stats": _cache_stats,
    "clear_user": _clear_user,
    "duplicate_call_folder": _duplicate_call_folder,
    "wait_summer": _wait_summer,
    "payload_sizer": _payload_sizer,
    "timeout_marker": _timeout_marker,
    "serial_blocker": _serial_blocker,
    "connector_skip": _connector_skip,
    "batch_suggester": _batch_suggester,
    "retry_cap": _retry_cap,
    "idle_gap": _idle_gap,
    "call_plan": _call_plan,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "al_reasoning",
        "Optimisation du raisonnement",
        (
            "redundant_step_pruner",
            "depth_selector",
            "useless_branch_cutter",
            "intermediate_reuse",
            "verification_keeper",
            "early_answer_gate",
            "budget_cap",
            "duplicate_evidence_folder",
            "reflection_limiter",
            "step_cost_estimator",
        ),
    ),
    (
        "al_memory",
        "Optimisation de la mémoire",
        (
            "relevant_filter",
            "repeated_read_guard",
            "context_limiter",
            "subject_index",
            "user_partition",
            "stale_marker",
            "sensitive_skip",
            "empty_recall_short_circuit",
            "key_batch",
            "working_set_size",
        ),
    ),
    (
        "al_parallel",
        "Coordination parallèle des agents",
        (
            "dependency_sorter",
            "independent_grouper",
            "serial_guard",
            "delegation_skip",
            "width_cap",
            "join_point",
            "failure_stop",
            "permission_before_parallel",
            "parallel_plan",
            "critical_path",
        ),
    ),
    (
        "al_routing",
        "Routage des moteurs",
        (
            "task_classifier",
            "local_first",
            "privacy_gate",
            "availability_filter",
            "latency_rank",
            "cost_rank",
            "fallback_local",
            "quality_floor",
            "route_guard",
            "route_explain",
        ),
    ),
    (
        "al_cache",
        "Cache et réutilisation",
        (
            "deterministic_store",
            "user_isolation",
            "hit_lookup",
            "stale_invalidate",
            "private_tag",
            "capacity_evict",
            "non_deterministic_refuse",
            "sensitive_refuse",
            "cache_stats",
            "clear_user",
        ),
    ),
    (
        "al_network",
        "Réseau et connecteurs",
        (
            "duplicate_call_folder",
            "wait_summer",
            "payload_sizer",
            "timeout_marker",
            "serial_blocker",
            "connector_skip",
            "batch_suggester",
            "retry_cap",
            "idle_gap",
            "call_plan",
        ),
    ),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [
        {"super_id": super_id, "name": name, "agents": list(agents)}
        for super_id, name, agents in _SUPERS
    ]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {
            "super_id": super_id,
            "agent_id": agent_id,
            "status": "FAILED",
            "result": {"reason": "unknown_agent"},
            "external_execution": False,
        }
    status, result = _HANDLERS[agent_id](payload or {})
    result["azure_used"] = False
    result["models_called"] = False
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)


def advise(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    domains: list[str] = []
    if _text(data):
        domains.append("al_reasoning")
    if _rows(data.get("memories")):
        domains.append("al_memory")
    if _tasks(data):
        domains.append("al_parallel")
    if _rows(data.get("candidates")) or _strings(data.get("candidates")):
        domains.append("al_routing")
    if isinstance(data.get("key"), str):
        domains.append("al_cache")
    if _calls(data):
        domains.append("al_network")
    return {
        "status": "COMPLETED",
        "result": {
            "domains": domains,
            "kernel_called": False,
            "second_brain": False,
            "applied_to_kernel": False,
            "target_reduction": 0.5,
            "gain_claimed": False,
        },
        "external_execution": False,
    }
