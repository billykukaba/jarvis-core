"""FUNET social pole. Six super-intelligences reuse the existing FUNET catalog."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.group_funet.registry import list_super_agents as funet_supers
from app.group_social.registry import list_super_agents, run_agent


class GroupSocialTests(unittest.TestCase):
    def test_six_supers_stay_outside_the_kernel_catalog(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        funet = {agent for item in funet_supers() for agent in item["agents"]}
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(len(supers), 6)
        self.assertEqual(len(identifiers), 60)
        self.assertEqual(len(set(identifiers)), 60)
        self.assertTrue(funet.isdisjoint(identifiers))
        self.assertEqual(len(catalog), 20)
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, slot: str, payload: dict, **expected: object) -> None:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            self.assertEqual(result["status"], expected.get("status", "COMPLETED"), slot)
            for key, value in expected.items():
                if key == "status":
                    continue
                self.assertEqual(result["result"].get(key), value, slot)
            seen.append(slot)

        check("soc_social_graph", "soc_relationship_graph", {"edges": [{"source": "ada", "target": "beau", "kind": "ami"}]}, links=["ada->beau"], count=1, fetched=False)
        check("soc_social_graph", "soc_interest_graph", {"interests": [{"user": "ada", "topic": "musique"}]}, groups={"musique": ["ada"]}, inferred=False)
        check("soc_social_graph", "soc_community_graph", {"members": [{"community": "studio", "user": "ada"}]}, communities={"studio": ["ada"]}, fetched=False)
        check("soc_social_graph", "soc_creator_graph", {"edges": [{"source": "ada", "target": "beau", "kind": "suit"}]}, audience=["beau"], count=1, fetched=False)
        check("soc_social_graph", "soc_trust_graph", {"edges": [{"source": "ada", "target": "beau", "trust": 0.2}, {"source": "beau", "target": "ada", "trust": 0.4}]}, mean=0.3, inferred=False)
        check("soc_social_graph", "soc_interaction_graph", {"edges": [{"source": "ada", "target": "beau"}], "likes": 1, "shares": 1, "comments": 1}, count=1, score=4, vectors_written=False)
        check("soc_social_graph", "soc_influence_graph", {"nodes": [{"id": "ada", "score": 1}, {"id": "beau", "score": 5}]}, highest="beau", inferred=False)
        check("soc_social_graph", "soc_group_graph", {"groups": [{"id": "studio"}]}, ids=["studio"], count=1, fetched=False)
        check("soc_social_graph", "soc_social_recommendation", {"interests": ["musique"], "options": ["musique", "sport"]}, chosen=["musique"], inferred=False, sent=False)
        check("soc_social_graph", "soc_social_context", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)

        check("soc_feed", "soc_feed_recommendation", {"interests": ["musique"], "videos": [{"id": "v1", "topic": "musique"}]}, chosen=["v1"], feed_rewritten=False)
        check("soc_feed", "soc_feed_ranking", {"videos": [{"id": "bas", "score": 1}, {"id": "haut", "score": 5}]}, order=["haut", "bas"], feed_rewritten=False)
        check("soc_feed", "soc_trend_detection", {"counts": {"a": 1, "b": 3}}, top="b", trend_fetched=False, injected=False)
        check("soc_feed", "soc_feed_diversity", {"categories": ["a", "a", "a", "a", "a", "b"]}, counts={"a": 5, "b": 1}, dominated=True, feed_rewritten=False)
        check("soc_feed", "soc_feed_anti_bubble", {"categories": ["musique", "musique", "musique", "musique", "musique"], "alternatives": ["sport"]}, dominated=True, suggestion="sport", feed_rewritten=False)
        check("soc_feed", "soc_feed_personalization", {"user_id": "ada", "videos": [{"id": "v1", "user_id": "ada"}, {"id": "v2", "user_id": "beau"}]}, chosen=["v1"], mixed=False)
        check("soc_feed", "soc_watch_time", {"seconds": [10, 5]}, seconds=15.0, collected=False)
        check("soc_feed", "soc_content_understanding", {"text": "une video"}, category="video", model_used=False)
        check("soc_feed", "soc_feed_preloading", {"items": ["a", "b", "c", "d"]}, next=["a", "b", "c"], bytes_fetched=False)
        check("soc_feed", "soc_feed_evolution", {"previous": ["musique"], "current": ["sport"]}, changed=True, applied=False)

        check("soc_camera", "soc_camera_intelligence", {"scene": "bright"}, plan="shorter", accepted=True, captured=False, image_read=False)
        check("soc_camera", "soc_camera_depth", {"depths": [1, 3]}, min=1.0, max=3.0, depth_computed=True, image_read=False)
        check("soc_camera", "soc_camera_segmentation", {"regions": [{"kind": "person", "name": "ada"}]}, person=["ada"], object=[], background=[], image_analyzed=False)
        check("soc_camera", "soc_camera_tracking", {"points": [[0, 0], [1, 1]]}, points=2, moved=True, tracked=False)
        check("soc_camera", "soc_camera_ar", {"name": "table", "x": 1, "y": 2}, name="table", placed=True, rendered=False)
        check("soc_camera", "soc_camera_vfx", {"left": [0, 0, 0], "right": [2, 2, 2]}, color=[1.0, 1.0, 1.0], blended=True)
        check("soc_camera", "soc_camera_stabilization", {"offsets": [1, 3]}, mean=2.0, stabilized=False)
        check("soc_camera", "soc_camera_lighting", {"brightness": 0.2}, level="low", synced=False)
        check("soc_camera", "soc_camera_objects", {"labels": ["chat", "avion"]}, found=["chat"], image_analyzed=False)
        check("soc_camera", "soc_camera_gpu", {"tasks": ["a", "b"]}, kept=["a"], queued=["b"], gpu_used=False)

        check("soc_safety", "soc_toxicity", {"text": "idiot"}, text="…", flagged=True, blocked=False, decision_made=False)
        check("soc_safety", "soc_harassment", {"target": "ada", "messages": [{"text": "ada idiot"}]}, flagged=True, accounts_banned=False, blocked=False)
        check("soc_safety", "soc_hate_speech", {"text": "haine"}, flagged=True, blocked=False, decision_made=False)
        check("soc_safety", "soc_violence", {"labels": ["violence"]}, flagged=True, image_analyzed=False, decision_made=False)
        check("soc_safety", "soc_nudity", {"labels": ["nudity"]}, flagged=True, image_analyzed=False, decision_made=False)
        check("soc_safety", "soc_scam_detection", {"text": "donne ton mot de passe"}, flagged=True, reasons=["credential_request"], blocked_automatically=False, accounts_banned=False)
        check("soc_safety", "soc_deepfake_detection", {"blink_rate": 0}, flagged=True, image_analyzed=False)
        check("soc_safety", "soc_fact_checking", {"claim": "pluie", "sources": ["forte pluie"]}, supported=True, searched=False, official_source_fetched=False)
        check("soc_safety", "soc_bot_detection", {"messages": [{"author": "ada", "text": "salut"}, {"author": "ada", "text": "salut"}, {"author": "ada", "text": "salut"}]}, flagged=True, accounts_banned=False)
        check("soc_safety", "soc_safety_escalation", {"severity": "high"}, escalated=True, action_taken=False, banned=False, sent=False)

        check("soc_mediator", "soc_conflict_detection", {"views": ["oui", "non"]}, conflict=True, absolute_judge=False, punished=False)
        check("soc_mediator", "soc_conflict_summary", {"messages": ["bonjour", "ada"]}, summary="bonjour | ada", count=2, sent=False, model_used=False)
        check("soc_mediator", "soc_mediation", {"views": ["oui", "non"]}, path="clarifier", applied=False, absolute_judge=False)
        check("soc_mediator", "soc_humor_tribunal", {"text": "mdr"}, humor=True, aggression=False, punished=False)
        check("soc_mediator", "soc_group_mood", {"messages": ["merci"]}, label="positive", certainty=False, sensor_read=False)
        check("soc_mediator", "soc_spoiler_protection", {"text": "spoiler: la fin", "protect": True}, text="spoiler: …", present=True, revealed=False)
        check("soc_mediator", "soc_hate_protection", {"text": "haine"}, flagged=True, blocked=False)
        check("soc_mediator", "soc_emergency_intercom", {"severity": "high"}, escalated=True, sent=False, banned=False)
        check("soc_mediator", "soc_social_balance", {"authors": ["ada", "ada", "ada", "ada", "ada", "beau"]}, balanced=False, quiet="beau")
        check("soc_mediator", "soc_resolution", {"rule": "pause"}, chosen="pause", accepted=True, applied=False)

        check("soc_creator", "soc_creator_profiles", {"name": "ada", "topics": ["musique"]}, name="ada", topics=["musique"], published=False, disk_touched=False)
        check("soc_creator", "soc_digital_assets", {"names": ["mesh", "texture"]}, count=2, stored_external=False)
        check("soc_creator", "soc_creator_marketplace", {"title": "pack", "price": 2}, title="pack", accepted=True, listed=False, published=False)
        check("soc_creator", "soc_monetization", {"price": 5}, price=5.0, accepted=True, charged=False, paid=False)
        check("soc_creator", "soc_licensing", {"license": "personnel"}, license="personnel", accepted=True, commercial=False, transferred=False)
        check("soc_creator", "soc_creator_collaboration", {"users": ["ada", "beau"]}, count=2, sent=False)
        check("soc_creator", "soc_creator_analytics", {"views": 10, "likes": 2}, score=12.0, collected=False)
        check("soc_creator", "soc_rewards", {"points": 10, "goal": 8}, reached=True, granted=False)
        check("soc_creator", "soc_challenges", {"challenges": [{"name": "b", "at": "2"}, {"name": "a", "at": "1"}]}, order=["a", "b"], started=False)
        check("soc_creator", "soc_creator_discovery", {"interests": ["musique"], "creators": [{"id": "ada", "topics": ["musique"]}, {"id": "beau", "topics": ["sport"]}]}, chosen=["ada"], fetched=False)

        self.assertEqual(len(seen), 60)

    def test_safety_and_money_are_not_executed(self) -> None:
        insult = run_agent("soc_mediator", "soc_humor_tribunal", {"text": "idiot"})
        self.assertFalse(insult["result"]["humor"])
        self.assertTrue(insult["result"]["aggression"])
        self.assertFalse(insult["result"]["punished"])
        scam = run_agent("soc_safety", "soc_scam_detection", {"text": "http://bit.ly/cadeau"})
        self.assertTrue(scam["result"]["flagged"])
        self.assertFalse(scam["result"]["accounts_banned"])
        self.assertFalse(scam["result"]["blocked_automatically"])
        camera = run_agent("soc_camera", "soc_camera_intelligence", {"scene": "dark"})
        self.assertFalse(camera["result"]["captured"])
        self.assertFalse(camera["result"]["image_read"])
        money = run_agent("soc_creator", "soc_monetization", {"price": 5})
        self.assertFalse(money["result"]["charged"])
        self.assertFalse(money["result"]["paid"])
        fact = run_agent("soc_safety", "soc_fact_checking", {"claim": "pluie", "sources": []})
        self.assertFalse(fact["result"]["supported"])
        self.assertFalse(fact["result"]["searched"])
