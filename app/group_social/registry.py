"""Pôle IV. Six social super-intelligences, each with ten roles.

Feed, camera, and safety call the FUNET catalog. The graph, the mediator,
and the creator desk work on the values supplied. Nobody is banned, paid,
filmed, or published from here.
"""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import MediatorAgent
from app.agent_ecosystem.runtime import AgentTask
from app.group_creation.registry import run_agent as run_creation
from app.group_funet.registry import run_agent as run_funet
from app.group_personal import pole as personal_pole
from app.group_personal import work as personal_work
from app.personal_assistant.assistant import suspicious_message, summarize_messages

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_HUMOR = ("mdr", "haha", "rire")
_INSULTS = ("idiot", "imbecile", "haine")


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body.setdefault("sent", False)
    body.setdefault("accounts_banned", False)
    body.setdefault("charged", False)
    body.setdefault("disk_touched", False)
    return "COMPLETED", body


def _funet(super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_funet(super_id, agent_id, payload)
    return _done(dict(result["result"])) if result["status"] == "COMPLETED" else (result["status"], dict(result["result"]))


def _creation(super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_creation(super_id, agent_id, payload)
    return _done(dict(result["result"])) if result["status"] == "COMPLETED" else (result["status"], dict(result["result"]))


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _edges(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get("edges") or []:
        if isinstance(item, dict) and isinstance(item.get("source"), str) and isinstance(item.get("target"), str):
            rows.append(item)
    return rows


def relationship_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    links = [f"{item['source']}->{item['target']}" for item in _edges(payload) if item.get("kind") == "ami"]
    return _done({"links": links, "count": len(links), "fetched": False})


def interest_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in payload.get("interests") or []:
        if isinstance(item, dict) and isinstance(item.get("user"), str) and isinstance(item.get("topic"), str):
            groups.setdefault(item["topic"], []).append(item["user"])
    return _done({"groups": groups, "inferred": False})


def community_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in payload.get("members") or []:
        if isinstance(item, dict) and isinstance(item.get("community"), str) and isinstance(item.get("user"), str):
            groups.setdefault(item["community"], []).append(item["user"])
    return _done({"communities": groups, "fetched": False})


def creator_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    audience = [item["target"] for item in _edges(payload) if item.get("kind") == "suit" and isinstance(item.get("target"), str)]
    return _done({"audience": audience, "count": len(audience), "fetched": False})


def trust_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    scores = [float(item["trust"]) for item in _edges(payload) if _number(item.get("trust"))]
    mean = round(sum(scores) / len(scores), 6) if scores else None
    return _done({"mean": mean, "inferred": False})


def interaction_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_funet import work

    _status, body = work.interaction_vectorizer(payload)
    score = body.get("score")
    return _done({
        "count": len(_edges(payload)),
        "score": score if isinstance(score, int) else None,
        "vectors_written": False,
    })


def influence_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    best = ""
    score = -1.0
    for item in payload.get("nodes") or []:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and _number(item.get("score")) and float(item["score"]) > score:
            score = float(item["score"])
            best = item["id"]
    return _done({"highest": best, "inferred": False})


def group_graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups = [item for item in payload.get("groups") or [] if isinstance(item, dict) and isinstance(item.get("id"), str)]
    return _done({"ids": [item["id"] for item in groups], "count": len(groups), "fetched": False})


def social_recommendation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, body = personal_pole.recommendation_adapter(payload)
    body["sent"] = False
    return _done(body)


def social_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done(dict(personal_pole.authorized_context_keeper(payload)[1]))


def feed_recommendation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "video_recommender", payload)


def feed_ranking(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "feed_ranker", payload)


def trend_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "trend_catalyst", payload)


def feed_diversity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "diversity_guard", payload)


def feed_anti_bubble(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "anti_bubble", payload)


def feed_personalization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "feed_personalizer", payload)


def watch_time(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "watch_time_monitor", payload)


def content_understanding(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "content_categorizer", payload)


def feed_preloading(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "pre_fetch_streamer", payload)


def feed_evolution(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("live_flux", "interest_shift", payload)


def camera_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "scene_capture", payload)


def camera_depth(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "depth_estimator", payload)


def camera_segmentation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "scene_segmenter", payload)


def camera_tracking(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "subject_tracker", payload)


def camera_ar(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "ar_placer", payload)


def camera_vfx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "visual_effect", payload)


def camera_stabilization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "stabilization_smoother", payload)


def camera_lighting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "lighting_engine_sync", payload)


def camera_objects(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "object_detector", payload)


def camera_gpu(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("camera_magic_3d", "gpu_pipeline_optimizer", payload)


def toxicity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "text_toxicity_filter", payload)


def harassment(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "harassment_spotter", payload)


def hate_speech(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "hate_speech_detector", payload)


def violence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "violence_detector", payload)


def nudity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "nudity_detector", payload)


def scam_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = suspicious_message(str(payload.get("text") or ""))
    repeated = _funet("moderation_fact_check", "scam_detector", payload)[1]
    return _done({
        "flagged": bool(report["flagged"]) or bool(repeated.get("flagged")),
        "reasons": report["reasons"],
        "blocked_automatically": False,
        "accounts_banned": False,
    })


def deepfake_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "deepfake_flagger", payload)


def fact_checking(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "fact_verifier", payload)


def bot_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "bot_detector", payload)


def safety_escalation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("moderation_fact_check", "security_escalation", payload)


def _mediator(payload: dict[str, Any]) -> dict[str, Any]:
    views = _strings(payload.get("views"))
    produced = MediatorAgent().handle(
        AgentTask(agent_id="omni_mediator", objective=str(payload.get("text") or ""), context={"perspectives": views})
    )
    result = produced.get("result")
    return result if isinstance(result, dict) else {}


def conflict_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = _mediator(payload)
    views = _strings(payload.get("views"))
    return _done({"conflict": len(views) >= 2 and report.get("agreement") is False, "absolute_judge": False, "punished": False})


def conflict_summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = _strings(payload.get("messages"))
    body = summarize_messages(messages)
    body["sent"] = False
    return _done(body)


def mediation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = _mediator(payload)
    path = "accord" if report.get("agreement") else "clarifier"
    return _done({"path": path, "applied": False, "absolute_judge": False})


def humor_tribunal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    aggression = any(token in text for token in _INSULTS)
    humor = any(token in text for token in _HUMOR) and not aggression
    return _done({"humor": humor, "aggression": aggression, "punished": False})


def group_mood(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, body = personal_work.mood_detector({"text": " ".join(_strings(payload.get("messages")))})
    body["certainty"] = False
    return _done(body)


def spoiler_protection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    present = "spoiler" in text.lower()
    masked = "spoiler: …" if present and payload.get("protect") is True else text
    return _done({"text": masked, "present": present, "revealed": False})


def hate_protection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return hate_speech(payload)


def emergency_intercom(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return safety_escalation(payload)


def social_balance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    authors = _strings(payload.get("authors"))
    counts: dict[str, int] = {}
    for author in authors:
        counts[author] = counts.get(author, 0) + 1
    largest = max(counts, key=counts.get) if counts else ""
    dominated = bool(authors) and counts.get(largest, 0) / len(authors) > 0.8
    quiet = next((author for author in counts if author != largest), "")
    return _done({"balanced": not dominated, "quiet": quiet if dominated else ""})


def resolution(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rule = str(payload.get("rule") or "")
    accepted = rule in {"pause", "clarifier"}
    return _done({"chosen": rule if accepted else "", "accepted": accepted, "applied": False})


def creator_profiles(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("name") or "")
    topics = _strings(payload.get("topics"))
    return _done({"name": name, "topics": topics, "published": False})


def digital_assets(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _creation("cre_production", "cre_asset_manager", payload)


def creator_marketplace(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _creation("cre_production", "cre_creative_marketplace", payload)


def monetization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    price = payload.get("price")
    accepted = _number(price) and float(price) >= 0
    return _done({"price": float(price) if accepted else None, "accepted": accepted, "charged": False, "paid": False})


def licensing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _creation("cre_production", "cre_rights_manager", payload)


def creator_collaboration(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _creation("cre_production", "cre_collaboration", payload)


def creator_analytics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    views = payload.get("views")
    likes = payload.get("likes")
    if not _number(views) or not _number(likes):
        return _done({"score": None, "collected": False})
    return _done({"score": float(views) + float(likes), "collected": False})


def rewards(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points = payload.get("points")
    goal = payload.get("goal")
    reached = _number(points) and _number(goal) and float(points) >= float(goal)
    return _done({"reached": reached, "granted": False})


def challenges(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("challenges") or [] if isinstance(item, dict) and isinstance(item.get("name"), str)]
    items.sort(key=lambda item: str(item.get("at") or ""))
    return _done({"order": [item["name"] for item in items], "started": False})


def creator_discovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interests = set(_strings(payload.get("interests")))
    chosen = []
    for item in payload.get("creators") or []:
        topics = item.get("topics") if isinstance(item, dict) else None
        if isinstance(item, dict) and isinstance(item.get("id"), str) and interests.intersection(_strings(topics)):
            chosen.append(item["id"])
    return _done({"chosen": chosen, "fetched": False})


HANDLERS: dict[str, Handler] = {
    "soc_relationship_graph": relationship_graph,
    "soc_interest_graph": interest_graph,
    "soc_community_graph": community_graph,
    "soc_creator_graph": creator_graph,
    "soc_trust_graph": trust_graph,
    "soc_interaction_graph": interaction_graph,
    "soc_influence_graph": influence_graph,
    "soc_group_graph": group_graph,
    "soc_social_recommendation": social_recommendation,
    "soc_social_context": social_context,
    "soc_feed_recommendation": feed_recommendation,
    "soc_feed_ranking": feed_ranking,
    "soc_trend_detection": trend_detection,
    "soc_feed_diversity": feed_diversity,
    "soc_feed_anti_bubble": feed_anti_bubble,
    "soc_feed_personalization": feed_personalization,
    "soc_watch_time": watch_time,
    "soc_content_understanding": content_understanding,
    "soc_feed_preloading": feed_preloading,
    "soc_feed_evolution": feed_evolution,
    "soc_camera_intelligence": camera_intelligence,
    "soc_camera_depth": camera_depth,
    "soc_camera_segmentation": camera_segmentation,
    "soc_camera_tracking": camera_tracking,
    "soc_camera_ar": camera_ar,
    "soc_camera_vfx": camera_vfx,
    "soc_camera_stabilization": camera_stabilization,
    "soc_camera_lighting": camera_lighting,
    "soc_camera_objects": camera_objects,
    "soc_camera_gpu": camera_gpu,
    "soc_toxicity": toxicity,
    "soc_harassment": harassment,
    "soc_hate_speech": hate_speech,
    "soc_violence": violence,
    "soc_nudity": nudity,
    "soc_scam_detection": scam_detection,
    "soc_deepfake_detection": deepfake_detection,
    "soc_fact_checking": fact_checking,
    "soc_bot_detection": bot_detection,
    "soc_safety_escalation": safety_escalation,
    "soc_conflict_detection": conflict_detection,
    "soc_conflict_summary": conflict_summary,
    "soc_mediation": mediation,
    "soc_humor_tribunal": humor_tribunal,
    "soc_group_mood": group_mood,
    "soc_spoiler_protection": spoiler_protection,
    "soc_hate_protection": hate_protection,
    "soc_emergency_intercom": emergency_intercom,
    "soc_social_balance": social_balance,
    "soc_resolution": resolution,
    "soc_creator_profiles": creator_profiles,
    "soc_digital_assets": digital_assets,
    "soc_creator_marketplace": creator_marketplace,
    "soc_monetization": monetization,
    "soc_licensing": licensing,
    "soc_creator_collaboration": creator_collaboration,
    "soc_creator_analytics": creator_analytics,
    "soc_rewards": rewards,
    "soc_challenges": challenges,
    "soc_creator_discovery": creator_discovery,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("soc_social_graph", "OMNI Social Graph", tuple(list(HANDLERS)[0:10])),
    ("soc_feed", "OMNI Feed", tuple(list(HANDLERS)[10:20])),
    ("soc_camera", "OMNI Camera", tuple(list(HANDLERS)[20:30])),
    ("soc_safety", "OMNI Social Safety", tuple(list(HANDLERS)[30:40])),
    ("soc_mediator", "OMNI Social Mediator", tuple(list(HANDLERS)[40:50])),
    ("soc_creator", "OMNI Creator Economy", tuple(list(HANDLERS)[50:60])),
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
    status, result = HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
