import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.brain.router import router as brain_router
from app.chat.router import router as chat_router
from app.api.memory import router as memory_router
from app.habits.router import habits_router
from app.api.mood import router as mood_router
from app.api.presence import router as presence_router
from app.api.proactive import router as proactive_router
from app.achievements.router import achievements_router
from app.agi_orchestrator.router import agi_orchestrator_router
from app.autonomous_action_engine.router import autonomous_action_engine_router
from app.fusion_action.router import fusion_action_router
from app.chat_action.router import chat_action_router
from app.discover_action.router import discover_action_router
from app.content_preview.router import content_preview_router
from app.autonomous_research_engine.router import autonomous_research_engine_router
from app.activity_recognition_agent.router import activity_recognition_agent_router
from app.avatar_animations.router import avatar_animations_router
from app.awards.router import awards_router
from app.bookmarks.router import bookmarks_router
from app.browser_agent.router import browser_agent_router
from app.camera_analysis_agent.router import camera_analysis_agent_router
from app.certifications.router import certifications_router
from app.conferences.router import conferences_router
from app.conversation_manager.router import conversation_manager_router
from app.conversation_intelligence.router import conversation_intelligence_router
from app.cognitive_growth_tracker.router import cognitive_growth_tracker_router
from app.contacts.router import contacts_router
from app.courses.router import courses_router
from app.agent_ecosystem.router import agent_ecosystem_router
from app.cognitive_super_core.router import cognitive_super_core_router
from app.human_perception.router import human_perception_router
from app.creative_intelligence.router import creative_router
from app.sovereign_autonomy.router import sovereign_router
from app.avatar_media.router import avatar_media_router
from app.engines.router import engines_router
from app.context_fusion_engine.router import context_fusion_engine_router
from app.context.router import router as context_router
from app.decision.router import router as decision_router
from app.docx_reader_agent.router import docx_reader_agent_router
from app.education.router import education_router
from app.emotional_intelligence_tracker.router import emotional_intelligence_tracker_router
from app.emotion_recognition_agent.router import emotion_recognition_agent_router
from app.emotions.router import emotions_router
from app.experience.router import experience_router
from app.file_knowledge_extraction_agent.router import (
    file_knowledge_extraction_agent_router,
)
from app.face_recognition_agent.router import face_recognition_agent_router
from app.facial_expressions.router import facial_expressions_router
from app.general_ai_core.router import general_ai_core_router
from app.goal_execution_agent.router import goal_execution_agent_router
from app.goals.router import goals_router
from app.history.router import router as history_router
from app.infinite_memory_engine.router import infinite_memory_engine_router
from app.image_understanding_agent.router import image_understanding_agent_router
from app.intelligence_quotient_tracker.router import intelligence_quotient_tracker_router
from app.interests.router import interests_router
from app.journals.router import journals_router
from app.omni_backup_recovery_manager.router import (
    router as omni_backup_recovery_manager_router,
)
from app.omni_security_manager.router import router as omni_security_manager_router
from app.omni_deployment_manager.router import (
    router as omni_deployment_manager_router,
)
from app.omni_runtime_manager.router import router as omni_runtime_manager_router
from app.omni_final_system_completion.router import (
    router as omni_final_system_completion_router,
)
from app.omni_core_final_integration.router import (
    router as omni_core_final_integration_router,
)
from app.omni_agi_core.router import router as omni_agi_core_router
from app.omni_autonomous_core.router import router as omni_autonomous_core_router
from app.omni_unified_memory.router import omni_unified_memory_router
from app.omni_unified_agent_network.router import omni_unified_agent_network_router
from app.omni_unified_voice_system.router import router as omni_unified_voice_system_router
from app.omni_unified_vision_system.router import router as omni_unified_vision_system_router
from app.knowledge.router import router as knowledge_router
from app.knowledge_gap_detector.router import knowledge_gap_detector_router
from app.knowledge_graph_engine.router import knowledge_graph_engine_router
from app.learning_tracker.router import router as learning_tracker_router
from app.learning_planner.router import learning_planner_router
from app.languages.router import languages_router
from app.licenses.router import licenses_router
from app.long_term_memory.router import router as long_term_memory_router
from app.memberships.router import memberships_router
from app.meta_learning_engine.router import meta_learning_engine_router
from app.multi_agent_coordinator.router import multi_agent_coordinator_router
from app.news_monitoring_agent.router import news_monitoring_agent_router
from app.notifications.router import router as notifications_router
from app.notes.router import router as notes_router
from app.object_detection_agent.router import object_detection_agent_router
from app.object_tracking_agent.router import object_tracking_agent_router
from app.ocr_agent.router import ocr_agent_router
from app.pdf_reader_agent.router import pdf_reader_agent_router
from app.patents.router import patents_router
from app.portfolio.router import portfolio_router
from app.personal_knowledge_base_agent.router import (
    personal_knowledge_base_agent_router,
)
from app.personality.router import router as personality_router
from app.planning.router import router as planning_router
from app.pose_estimation_agent.router import pose_estimation_agent_router
from app.profile.router import router as profile_router
from app.project_manager_agent.router import project_manager_agent_router
from app.publications.router import publications_router
from app.projects.router import projects_router
from app.modules.scheduler.router import router as scheduler_router
from app.recommendations.router import router as recommendations_router
from app.reasoning.router import router as reasoning_router
from app.relationship_engine.router import relationship_engine_router
from app.reflection_engine.router import reflection_engine_router
from app.references.router import references_router
from app.research.router import research_router
from app.research_agent.router import research_agent_router
from app.scene_understanding_agent.router import scene_understanding_agent_router
from app.screen_analysis_agent.router import screen_analysis_agent_router
from app.self_correction_engine.router import self_correction_engine_router
from app.self_optimization_engine.router import self_optimization_engine_router
from app.self_improvement_engine.router import self_improvement_engine_router
from app.self_monitoring_engine.router import self_monitoring_engine_router
from app.self_evaluation_engine.router import self_evaluation_engine_router
from app.spreadsheet_reader_agent.router import spreadsheet_reader_agent_router
from app.strategic_thinking_engine.router import strategic_thinking_engine_router
from app.skills.router import skills_router
from app.skill_evolution_engine.router import skill_evolution_engine_router
from app.speech_to_text_agent.router import speech_to_text_agent_router
from app.system_intelligence_hub.router import system_intelligence_hub_router
from app.text_to_speech_agent.router import text_to_speech_agent_router
from app.tasks.router import tasks_router
from app.testimonials.router import testimonials_router
from app.tools.router import router as tools_router
from app.user_timeline_engine.router import user_timeline_engine_router
from app.user_state.router import router as user_state_router
from app.vision_agent.router import vision_agent_router
from app.volunteer.router import volunteer_router
from app.voice_emotion_mappings.router import voice_emotion_mappings_router
from app.voice_personalities.router import voice_personalities_router
from app.world_model_engine.router import world_model_engine_router
from app.website_automation_agent.router import website_automation_agent_router
from app.websearch.router import router as websearch_router
from app.workflow_engine.router import workflow_engine_router

logging.basicConfig(level=logging.DEBUG)

# Official identity is OMNI. Historical /omni_* paths stay for compatibility.
_OMNI_ROUTE_ALIASES = (
    ("/omni_agi_core", "/omni_agi_core"),
    ("/omni_autonomous_core", "/omni_autonomous_core"),
    ("/omni_backup_recovery_manager", "/omni_backup_recovery_manager"),
    ("/omni_core_final_integration", "/omni_core_final_integration"),
    ("/omni_deployment_manager", "/omni_deployment_manager"),
    ("/omni_final_system_completion", "/omni_final_system_completion"),
    ("/omni_runtime_manager", "/omni_runtime_manager"),
    ("/omni_security_manager", "/omni_security_manager"),
    ("/omni_unified_agent_network", "/omni_unified_agent_network"),
    ("/omni_unified_memory", "/omni_unified_memory"),
    ("/omni_unified_vision_system", "/omni_unified_vision_system"),
    ("/omni_unified_voice_system", "/omni_unified_voice_system"),
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="OMNI CORE",
        description=(
            "OMNI Intelligence backend. Routes prefixed with /omni_* remain "
            "the stable contract; matching /omni_* aliases are rewritten to them."
        ),
        version="0.1",
    )

    @app.middleware("http")
    async def omni_legacy_path_alias(request: Request, call_next):
        path = request.scope.get("path") or ""
        for omni_prefix, omni_prefix in _OMNI_ROUTE_ALIASES:
            if path == omni_prefix or path.startswith(omni_prefix + "/"):
                request.scope["path"] = omni_prefix + path[len(omni_prefix) :]
                break
        return await call_next(request)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "name": "OMNI CORE",
            "identity": "OMNI",
            "version": "0.1",
        }

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "online",
        }

    app.include_router(presence_router)
    app.include_router(habits_router)
    app.include_router(memory_router)
    app.include_router(context_router)
    app.include_router(context_fusion_engine_router)
    app.include_router(history_router)
    app.include_router(infinite_memory_engine_router)
    app.include_router(image_understanding_agent_router)
    app.include_router(intelligence_quotient_tracker_router)
    app.include_router(interests_router)
    app.include_router(portfolio_router)
    app.include_router(journals_router)
    app.include_router(omni_unified_memory_router)
    app.include_router(omni_unified_agent_network_router)
    app.include_router(omni_unified_voice_system_router)
    app.include_router(omni_unified_vision_system_router)
    app.include_router(achievements_router)
    app.include_router(agi_orchestrator_router)
    app.include_router(omni_agi_core_router)
    app.include_router(omni_core_final_integration_router)
    app.include_router(omni_final_system_completion_router)
    app.include_router(omni_runtime_manager_router)
    app.include_router(omni_deployment_manager_router)
    app.include_router(omni_security_manager_router)
    app.include_router(omni_backup_recovery_manager_router)
    app.include_router(omni_autonomous_core_router)
    app.include_router(activity_recognition_agent_router)
    app.include_router(autonomous_action_engine_router)
    app.include_router(fusion_action_router)
    app.include_router(chat_action_router)
    app.include_router(discover_action_router)
    app.include_router(content_preview_router)
    app.include_router(autonomous_research_engine_router)
    app.include_router(avatar_animations_router)
    app.include_router(awards_router)
    app.include_router(long_term_memory_router)
    app.include_router(memberships_router)
    app.include_router(multi_agent_coordinator_router)
    app.include_router(knowledge_router)
    app.include_router(knowledge_gap_detector_router)
    app.include_router(knowledge_graph_engine_router)
    app.include_router(learning_tracker_router)
    app.include_router(learning_planner_router)
    app.include_router(meta_learning_engine_router)
    app.include_router(languages_router)
    app.include_router(licenses_router)
    app.include_router(mood_router)
    app.include_router(notifications_router)
    app.include_router(news_monitoring_agent_router)
    app.include_router(notes_router)
    app.include_router(object_detection_agent_router)
    app.include_router(object_tracking_agent_router)
    app.include_router(ocr_agent_router)
    app.include_router(bookmarks_router)
    app.include_router(browser_agent_router)
    app.include_router(camera_analysis_agent_router)
    app.include_router(contacts_router)
    app.include_router(courses_router)
    app.include_router(education_router)
    app.include_router(emotional_intelligence_tracker_router)
    app.include_router(emotion_recognition_agent_router)
    app.include_router(emotions_router)
    app.include_router(face_recognition_agent_router)
    app.include_router(file_knowledge_extraction_agent_router)
    app.include_router(facial_expressions_router)
    app.include_router(goal_execution_agent_router)
    app.include_router(general_ai_core_router)
    app.include_router(experience_router)
    app.include_router(certifications_router)
    app.include_router(conferences_router)
    app.include_router(conversation_manager_router)
    app.include_router(conversation_intelligence_router)
    app.include_router(cognitive_growth_tracker_router)
    app.include_router(personality_router)
    app.include_router(personal_knowledge_base_agent_router)
    app.include_router(goals_router)
    app.include_router(proactive_router)
    app.include_router(chat_router)
    app.include_router(profile_router)
    app.include_router(pose_estimation_agent_router)
    app.include_router(project_manager_agent_router)
    app.include_router(publications_router)
    app.include_router(patents_router)
    app.include_router(pdf_reader_agent_router)
    app.include_router(projects_router)
    app.include_router(recommendations_router)
    app.include_router(references_router)
    app.include_router(research_router)
    app.include_router(research_agent_router)
    app.include_router(self_evaluation_engine_router)
    app.include_router(self_correction_engine_router)
    app.include_router(self_improvement_engine_router)
    app.include_router(self_monitoring_engine_router)
    app.include_router(self_optimization_engine_router)
    app.include_router(scheduler_router)
    app.include_router(scene_understanding_agent_router)
    app.include_router(screen_analysis_agent_router)
    app.include_router(skills_router)
    app.include_router(spreadsheet_reader_agent_router)
    app.include_router(strategic_thinking_engine_router)
    app.include_router(skill_evolution_engine_router)
    app.include_router(speech_to_text_agent_router)
    app.include_router(system_intelligence_hub_router)
    app.include_router(text_to_speech_agent_router)
    app.include_router(reasoning_router)
    app.include_router(reflection_engine_router)
    app.include_router(relationship_engine_router)
    app.include_router(tasks_router)
    app.include_router(testimonials_router)
    app.include_router(planning_router)
    app.include_router(tools_router)
    app.include_router(user_state_router)
    app.include_router(user_timeline_engine_router)
    app.include_router(vision_agent_router)
    app.include_router(volunteer_router)
    app.include_router(voice_emotion_mappings_router)
    app.include_router(voice_personalities_router)
    app.include_router(websearch_router)
    app.include_router(world_model_engine_router)
    app.include_router(website_automation_agent_router)
    app.include_router(workflow_engine_router)
    app.include_router(decision_router)
    app.include_router(docx_reader_agent_router)
    app.include_router(brain_router)
    app.include_router(cognitive_super_core_router)
    app.include_router(agent_ecosystem_router)
    app.include_router(human_perception_router)
    app.include_router(creative_router)
    app.include_router(sovereign_router)
    app.include_router(avatar_media_router)
    app.include_router(engines_router)

    # FUNET Web tourne sur un autre port et appelle cette API depuis le navigateur.
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_methods=["*"],
        allow_headers=["*"],
    )

    return app


app = create_app()