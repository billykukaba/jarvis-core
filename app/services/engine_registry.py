from app.achievements.achievement_service_engine import AchievementServiceEngine
from app.agi_orchestrator.agi_orchestrator_engine import AGIOrchestratorEngine
from app.jarvis_agi_core.jarvis_agi_core_engine import JarvisAGICoreEngine
from app.jarvis_final_system_completion.jarvis_final_system_completion_engine import (
    JarvisFinalSystemCompletionEngine,
)
from app.jarvis_core_final_integration.jarvis_core_final_integration_engine import (
    JarvisCoreFinalIntegrationEngine,
)
from app.jarvis_backup_recovery_manager.jarvis_backup_recovery_manager_engine import (
    JarvisBackupRecoveryManagerEngine,
)
from app.jarvis_security_manager.jarvis_security_manager_engine import (
    JarvisSecurityManagerEngine,
)
from app.jarvis_deployment_manager.jarvis_deployment_manager_engine import (
    JarvisDeploymentManagerEngine,
)
from app.jarvis_runtime_manager.jarvis_runtime_manager_engine import (
    JarvisRuntimeManagerEngine,
)
from app.jarvis_autonomous_core.jarvis_autonomous_core_engine import (
    JarvisAutonomousCoreEngine,
)
from app.autonomous_action_engine.autonomous_action_engine_engine import (
    AutonomousActionEngine,
)
from app.autonomous_research_engine.autonomous_research_engine_engine import (
    AutonomousResearchEngine,
)
from app.activity_recognition_agent.activity_recognition_agent_engine import (
    ActivityRecognitionAgentEngine,
)
from app.avatar_animations.avatar_animation_service_engine import (
    AvatarAnimationServiceEngine,
)
from app.awards.award_service_engine import AwardServiceEngine
from app.bookmarks.bookmark_engine import BookmarkEngine
from app.browser_agent.browser_agent_engine import BrowserAgentEngine
from app.certifications.certification_service_engine import CertificationServiceEngine
from app.conferences.conference_service_engine import ConferenceServiceEngine
from app.conversation_manager.conversation_manager_engine import (
    ConversationManagerEngine,
)
from app.conversation_intelligence.conversation_intelligence_engine import (
    ConversationIntelligenceEngine,
)
from app.cognitive_growth_tracker.cognitive_growth_tracker_engine import (
    CognitiveGrowthTrackerEngine,
)
from app.contacts.contact_engine import ContactEngine
from app.courses.course_service_engine import CourseServiceEngine
from app.brain.brain_engine import BrainEngine
from app.chat.chat_engine import ChatEngine
from app.chat.conversation_history import ConversationHistory
from app.consciousness.goal_engine import GoalEngine
from app.consciousness.habit_engine import HabitEngine
from app.consciousness.mood_engine import MoodEngine
from app.consciousness.presence_engine import PresenceEngine
from app.consciousness.proactive_engine import ProactiveEngine
from app.context_fusion_engine.context_fusion_engine_engine import ContextFusionEngine
from app.context.context_engine import ContextEngine
from app.decision.decision_engine import DecisionEngine
from app.docx_reader_agent.docx_reader_agent_engine import DOCXReaderAgentEngine
from app.education.education_service_engine import EducationServiceEngine
from app.emotions.emotion_service_engine import EmotionServiceEngine
from app.emotional_intelligence_tracker.emotional_intelligence_tracker_engine import (
    EmotionalIntelligenceTrackerEngine,
)
from app.emotion_recognition_agent.emotion_recognition_agent_engine import (
    EmotionRecognitionAgentEngine,
)
from app.experience.experience_service_engine import ExperienceServiceEngine
from app.file_knowledge_extraction_agent.file_knowledge_extraction_agent_engine import (
    FileKnowledgeExtractionAgentEngine,
)
from app.face_recognition_agent.face_recognition_agent_engine import (
    FaceRecognitionAgentEngine,
)
from app.facial_expressions.facial_expression_service_engine import (
    FacialExpressionServiceEngine,
)
from app.goal_tracker.goal_tracker_engine import GoalTrackerEngine
from app.goals.goal_service_engine import GoalServiceEngine
from app.general_ai_core.general_ai_core_engine import GeneralAICoreEngine
from app.goal_execution_agent.goal_execution_agent_engine import GoalExecutionAgentEngine
from app.habits.habit_service_engine import HabitServiceEngine
from app.history.history_engine import HistoryEngine
from app.image_understanding_agent.image_understanding_agent_engine import (
    ImageUnderstandingAgentEngine,
)
from app.infinite_memory_engine.infinite_memory_engine_engine import (
    InfiniteMemoryEngine,
)
from app.interests.interest_service_engine import InterestServiceEngine
from app.intelligence_quotient_tracker.intelligence_quotient_tracker_engine import (
    IntelligenceQuotientTrackerEngine,
)
from app.journals.journal_service_engine import JournalServiceEngine
from app.jarvis_unified_memory.jarvis_unified_memory_engine import (
    JarvisUnifiedMemoryEngine,
)
from app.jarvis_unified_agent_network.jarvis_unified_agent_network_engine import (
    JarvisUnifiedAgentNetworkEngine,
)
from app.jarvis_unified_voice_system.jarvis_unified_voice_system_engine import (
    JarvisUnifiedVoiceSystemEngine,
)
from app.jarvis_unified_vision_system.jarvis_unified_vision_system_engine import (
    JarvisUnifiedVisionSystemEngine,
)
from app.knowledge.knowledge_engine import KnowledgeEngine
from app.official_knowledge.official_knowledge_base import OfficialKnowledgeBase
from app.knowledge_gap_detector.knowledge_gap_detector_engine import (
    KnowledgeGapDetectorEngine,
)
from app.knowledge_graph_engine.knowledge_graph_engine_engine import (
    KnowledgeGraphEngine,
)
from app.learning.learning_engine import LearningEngine
from app.learning_tracker.learning_tracker_engine import LearningTrackerEngine
from app.learning_planner.learning_planner_engine import LearningPlannerEngine
from app.licenses.license_service_engine import LicenseServiceEngine
from app.languages.language_service_engine import LanguageServiceEngine
from app.memory.memory_engine import MemoryEngine
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.long_term_memory.long_term_memory_engine import LongTermMemoryEngine
from app.memberships.membership_service_engine import MembershipServiceEngine
from app.meta_learning_engine.meta_learning_engine_engine import MetaLearningEngine
from app.multi_agent_coordinator.multi_agent_coordinator_engine import (
    MultiAgentCoordinatorEngine,
)
from app.notes.notes_engine import NotesEngine
from app.ocr_agent.ocr_agent_engine import OCRAgentEngine
from app.object_detection_agent.object_detection_agent_engine import (
    ObjectDetectionAgentEngine,
)
from app.object_tracking_agent.object_tracking_agent_engine import (
    ObjectTrackingAgentEngine,
)
from app.news_monitoring_agent.news_monitoring_agent_engine import (
    NewsMonitoringAgentEngine,
)
from app.notifications.notification_engine import NotificationEngine
from app.pdf_reader_agent.pdf_reader_agent_engine import PDFReaderAgentEngine
from app.patents.patent_service_engine import PatentServiceEngine
from app.portfolio.portfolio_service_engine import PortfolioServiceEngine
from app.personal_knowledge_base_agent.personal_knowledge_base_agent_engine import (
    PersonalKnowledgeBaseAgentEngine,
)
from app.personality.personality_engine import PersonalityEngine
from app.planning.planning_engine import PlanningEngine
from app.pose_estimation_agent.pose_estimation_agent_engine import (
    PoseEstimationAgentEngine,
)
from app.profile.profile_engine import ProfileEngine
from app.publications.publication_service_engine import PublicationServiceEngine
from app.project_memory.project_memory_engine import ProjectMemoryEngine
from app.projects.project_service_engine import ProjectServiceEngine
from app.project_manager_agent.project_manager_agent_engine import (
    ProjectManagerAgentEngine,
)
from app.camera_analysis_agent.camera_analysis_agent_engine import (
    CameraAnalysisAgentEngine,
)
from app.scene_understanding_agent.scene_understanding_agent_engine import (
    SceneUnderstandingAgentEngine,
)
from app.modules.scheduler.scheduler_engine import SchedulerEngine
from app.screen_analysis_agent.screen_analysis_agent_engine import (
    ScreenAnalysisAgentEngine,
)
from app.recommendations.recommendation_engine import RecommendationEngine
from app.reasoning.reasoning_engine import ReasoningEngine
from app.relationship_engine.relationship_engine_engine import RelationshipEngine
from app.reflection_engine.reflection_engine import ReflectionEngine
from app.references.reference_service_engine import ReferenceServiceEngine
from app.research.research_service_engine import ResearchServiceEngine
from app.research_agent.research_agent_engine import ResearchAgentEngine
from app.self_correction_engine.self_correction_engine_engine import (
    SelfCorrectionEngine,
)
from app.self_optimization_engine.self_optimization_engine_engine import (
    SelfOptimizationEngine,
)
from app.self_improvement_engine.self_improvement_engine_engine import (
    SelfImprovementEngine,
)
from app.self_monitoring_engine.self_monitoring_engine_engine import (
    SelfMonitoringEngine,
)
from app.self_evaluation_engine.self_evaluation_engine import SelfEvaluationEngine
from app.skills.skill_service_engine import SkillServiceEngine
from app.spreadsheet_reader_agent.spreadsheet_reader_agent_engine import (
    SpreadsheetReaderAgentEngine,
)
from app.strategic_thinking_engine.strategic_thinking_engine_engine import (
    StrategicThinkingEngine,
)
from app.speech_to_text_agent.speech_to_text_agent_engine import SpeechToTextAgentEngine
from app.system_intelligence_hub.system_intelligence_hub_engine import (
    SystemIntelligenceHubEngine,
)
from app.text_to_speech_agent.text_to_speech_agent_engine import TextToSpeechAgentEngine
from app.skill_evolution_engine.skill_evolution_engine import SkillEvolutionEngine
from app.task_manager.task_manager_engine import TaskManagerEngine
from app.tasks.task_engine import TaskEngine
from app.testimonials.testimonial_service_engine import TestimonialServiceEngine
from app.tools.tool_engine import ToolEngine
from app.user_timeline_engine.user_timeline_engine_engine import UserTimelineEngine
from app.user_state.user_state_engine import UserStateEngine
from app.volunteer.volunteer_service_engine import VolunteerServiceEngine
from app.vision_agent.vision_agent_engine import VisionAgentEngine
from app.voice_emotion_mappings.voice_emotion_mapping_engine import (
    VoiceEmotionMappingEngine,
)
from app.voice_personalities.voice_personality_engine import VoicePersonalityEngine
from app.world_model_engine.world_model_engine_engine import (
    WorldModelEngine,
    funet_realtime_awareness,
)
from app.website_automation_agent.website_automation_agent_engine import (
    WebsiteAutomationAgentEngine,
)
from app.websearch.websearch_engine import WebSearchEngine
from app.workflow_engine.workflow_engine import WorkflowEngine

presence_engine = PresenceEngine()
achievement_service_engine = AchievementServiceEngine()
agi_orchestrator = AGIOrchestratorEngine()
jarvis_agi_core = JarvisAGICoreEngine()
jarvis_core_final_integration = JarvisCoreFinalIntegrationEngine()
jarvis_final_system_completion = JarvisFinalSystemCompletionEngine()
jarvis_deployment_manager = JarvisDeploymentManagerEngine()
jarvis_security_manager = JarvisSecurityManagerEngine()
jarvis_backup_recovery_manager = JarvisBackupRecoveryManagerEngine()
jarvis_runtime_manager = JarvisRuntimeManagerEngine()
jarvis_autonomous_core = JarvisAutonomousCoreEngine()
activity_recognition_agent_engine = ActivityRecognitionAgentEngine()
autonomous_action_engine = AutonomousActionEngine()
autonomous_research_engine = AutonomousResearchEngine()
avatar_animation_service_engine = AvatarAnimationServiceEngine()
award_service_engine = AwardServiceEngine()
habit_engine = HabitEngine()
habit_service_engine = HabitServiceEngine()
journal_service_engine = JournalServiceEngine()
jarvis_unified_memory = JarvisUnifiedMemoryEngine()
jarvis_unified_agent_network = JarvisUnifiedAgentNetworkEngine()
jarvis_unified_voice_system = JarvisUnifiedVoiceSystemEngine()
jarvis_unified_vision_system = JarvisUnifiedVisionSystemEngine()
memory_engine = MemoryEngine()
memory_personalization_engine = MemoryPersonalizationEngine()
membership_service_engine = MembershipServiceEngine()
multi_agent_coordinator_engine = MultiAgentCoordinatorEngine()
context_engine = ContextEngine()
context_fusion_engine = ContextFusionEngine()
knowledge_engine = KnowledgeEngine()
official_knowledge_base = OfficialKnowledgeBase()
knowledge_gap_detector_engine = KnowledgeGapDetectorEngine()
knowledge_graph_engine = KnowledgeGraphEngine()
learning_engine = LearningEngine()
learning_tracker_engine = LearningTrackerEngine()
learning_planner_engine = LearningPlannerEngine()
meta_learning_engine = MetaLearningEngine()
license_service_engine = LicenseServiceEngine()
language_service_engine = LanguageServiceEngine()
mood_engine = MoodEngine()
notification_engine = NotificationEngine()
news_monitoring_agent_engine = NewsMonitoringAgentEngine()
patent_service_engine = PatentServiceEngine()
pdf_reader_agent_engine = PDFReaderAgentEngine()
docx_reader_agent_engine = DOCXReaderAgentEngine()
portfolio_service_engine = PortfolioServiceEngine()
pose_estimation_agent_engine = PoseEstimationAgentEngine()
notes_engine = NotesEngine()
ocr_agent_engine = OCRAgentEngine()
object_detection_agent_engine = ObjectDetectionAgentEngine()
object_tracking_agent_engine = ObjectTrackingAgentEngine()
bookmark_engine = BookmarkEngine()
browser_agent_engine = BrowserAgentEngine()
certification_service_engine = CertificationServiceEngine()
conference_service_engine = ConferenceServiceEngine()
conversation_manager_engine = ConversationManagerEngine()
conversation_intelligence_engine = ConversationIntelligenceEngine()
cognitive_growth_tracker_engine = CognitiveGrowthTrackerEngine()
contact_engine = ContactEngine()
course_service_engine = CourseServiceEngine()
education_service_engine = EducationServiceEngine()
emotion_service_engine = EmotionServiceEngine()
emotional_intelligence_tracker_engine = EmotionalIntelligenceTrackerEngine()
emotion_recognition_agent_engine = EmotionRecognitionAgentEngine()
face_recognition_agent_engine = FaceRecognitionAgentEngine()
file_knowledge_extraction_agent_engine = FileKnowledgeExtractionAgentEngine()
facial_expression_service_engine = FacialExpressionServiceEngine()
experience_service_engine = ExperienceServiceEngine()
personality_engine = PersonalityEngine()
personal_knowledge_base_agent_engine = PersonalKnowledgeBaseAgentEngine()
goal_engine = GoalEngine()
goal_tracker_engine = GoalTrackerEngine()
goal_service_engine = GoalServiceEngine()
general_ai_core = GeneralAICoreEngine()
goal_execution_agent_engine = GoalExecutionAgentEngine()
history_engine = HistoryEngine()
image_understanding_agent_engine = ImageUnderstandingAgentEngine()
infinite_memory_engine = InfiniteMemoryEngine()
interest_service_engine = InterestServiceEngine()
intelligence_quotient_tracker_engine = IntelligenceQuotientTrackerEngine()
long_term_memory_engine = LongTermMemoryEngine()
user_state_engine = UserStateEngine()
user_timeline_engine = UserTimelineEngine()
volunteer_service_engine = VolunteerServiceEngine()
vision_agent_engine = VisionAgentEngine()
voice_personality_engine = VoicePersonalityEngine()
voice_emotion_mapping_engine = VoiceEmotionMappingEngine()
project_memory_engine = ProjectMemoryEngine()
project_service_engine = ProjectServiceEngine()
project_manager_agent_engine = ProjectManagerAgentEngine()
publication_service_engine = PublicationServiceEngine()
recommendation_engine = RecommendationEngine()
reference_service_engine = ReferenceServiceEngine()
research_service_engine = ResearchServiceEngine()
research_agent_engine = ResearchAgentEngine()
self_evaluation_engine = SelfEvaluationEngine()
self_improvement_engine = SelfImprovementEngine()
self_optimization_engine = SelfOptimizationEngine()
self_correction_engine = SelfCorrectionEngine(
    memory=memory_personalization_engine,
)
self_monitoring_engine = SelfMonitoringEngine()
camera_analysis_agent_engine = CameraAnalysisAgentEngine()
scene_understanding_agent_engine = SceneUnderstandingAgentEngine()
scheduler_engine = SchedulerEngine()
screen_analysis_agent_engine = ScreenAnalysisAgentEngine()
skill_service_engine = SkillServiceEngine()
speech_to_text_agent_engine = SpeechToTextAgentEngine()
system_intelligence_hub = SystemIntelligenceHubEngine()
spreadsheet_reader_agent_engine = SpreadsheetReaderAgentEngine()
strategic_thinking_engine = StrategicThinkingEngine()
text_to_speech_agent_engine = TextToSpeechAgentEngine()
skill_evolution_engine = SkillEvolutionEngine()
task_manager_engine = TaskManagerEngine()
task_engine = TaskEngine()
testimonial_service_engine = TestimonialServiceEngine()
conversation_history = ConversationHistory(limit=50)
tool_engine = ToolEngine()
websearch_engine = WebSearchEngine()
world_model_engine = WorldModelEngine()
website_automation_agent_engine = WebsiteAutomationAgentEngine()
workflow_engine = WorkflowEngine()

proactive_engine = ProactiveEngine(
    habit_engine=habit_engine,
    memory_engine=memory_engine,
    mood_engine=mood_engine,
    goal_engine=goal_engine,
)

chat_engine = ChatEngine(
    memory_engine=memory_engine,
    mood_engine=mood_engine,
    goal_engine=goal_engine,
    habit_engine=habit_engine,
    conversation_history=conversation_history,
)

profile_engine = ProfileEngine(
    memory_engine=memory_engine,
    knowledge_engine=knowledge_engine,
    goal_engine=goal_engine,
    conversation_history=conversation_history,
)

reasoning_engine = ReasoningEngine(
    profile_engine=profile_engine,
    knowledge_engine=knowledge_engine,
    goal_engine=goal_engine,
)
reflection_engine = ReflectionEngine()
relationship_engine = RelationshipEngine()

planning_engine = PlanningEngine(
    profile_engine=profile_engine,
    reasoning_engine=reasoning_engine,
    goal_engine=goal_engine,
)

decision_engine = DecisionEngine(
    profile_engine=profile_engine,
    goal_engine=goal_engine,
    knowledge_engine=knowledge_engine,
    learning_engine=learning_engine,
    mood_engine=mood_engine,
    memory=memory_personalization_engine,
)

brain_engine = BrainEngine(
    memory_engine=memory_engine,
    knowledge_engine=knowledge_engine,
    learning_engine=learning_engine,
    goal_engine=goal_engine,
    mood_engine=mood_engine,
    profile_engine=profile_engine,
    reasoning_engine=reasoning_engine,
    planning_engine=planning_engine,
    decision_engine=decision_engine,
    websearch_engine=websearch_engine,
)


def _voice_core_turn(**kwargs):
    """Lazy Core turn for Voice Runtime (avoids import cycles)."""
    from app.jarvis_core.core_engine import process_jarvis_core

    return process_jarvis_core(
        chat_engine=chat_engine,
        personality_engine=personality_engine,
        awareness=funet_realtime_awareness,
        funet_context_engine=context_engine,
        official_knowledge=official_knowledge_base,
        memory=memory_personalization_engine,
        **kwargs,
    )


from app.azure.registry import azure_registry  # noqa: E402
from app.voice_runtime.manager import VoiceRuntimeManager  # noqa: E402
from app.action_engine.catalog import ActionCatalog  # noqa: E402
from app.action_engine.engine import AdvancedActionEngine  # noqa: E402
from app.action_engine.funet_registration import register_funet_actions  # noqa: E402

voice_runtime_manager = VoiceRuntimeManager(
    turn_fn=_voice_core_turn,
    memory=memory_personalization_engine,
    azure_speech=azure_registry.speech,
)

action_catalog = ActionCatalog()
register_funet_actions(action_catalog)
advanced_action_engine = AdvancedActionEngine(
    action_catalog,
    memory=memory_personalization_engine,
    correction=self_correction_engine,
)

from app.creator_intelligence.suite import CreatorIntelligenceSuite  # noqa: E402

creator_intelligence_suite = CreatorIntelligenceSuite(
    memory=memory_personalization_engine,
)

from app.fusion_intelligence.suite import FusionIntelligenceSuite  # noqa: E402

fusion_intelligence_suite = FusionIntelligenceSuite(
    memory=memory_personalization_engine,
    azure_translator=azure_registry.translator,
)

from app.social_intelligence.suite import SocialIntelligenceSuite  # noqa: E402

social_intelligence_suite = SocialIntelligenceSuite(
    memory=memory_personalization_engine,
)

from app.vision_accessibility.suite import VisionAccessibilitySuite  # noqa: E402

vision_accessibility_suite = VisionAccessibilitySuite(
    memory=memory_personalization_engine,
    azure_vision=azure_registry.vision,
)

from app.goal_collaboration.suite import GoalCollaborationSuite  # noqa: E402

goal_collaboration_suite = GoalCollaborationSuite(
    memory=memory_personalization_engine,
)

from app.multilingual.suite import MultilingualSuite  # noqa: E402

multilingual_suite = MultilingualSuite(
    memory=memory_personalization_engine,
    azure_translator=azure_registry.translator,
)

from app.trust_safety.suite import TrustSafetySuite  # noqa: E402

trust_safety_suite = TrustSafetySuite(
    memory=memory_personalization_engine,
)

from app.representative.suite import RepresentativeSuite  # noqa: E402

representative_suite = RepresentativeSuite(
    memory=memory_personalization_engine,
    trust_safety=trust_safety_suite,
)

# Étape 17 — Decision Assistant composes Goals / Creator (no parallel brain)
decision_engine.bind(
    memory=memory_personalization_engine,
    goals=goal_collaboration_suite,
    creator=creator_intelligence_suite,
)

from app.command_prediction.engine import CommandPredictionEngine  # noqa: E402

# Étape 18 — Command Prediction (compose Memory + HabitEngine + Proactive legacy)
command_prediction_engine = CommandPredictionEngine(
    memory=memory_personalization_engine,
    habits=habit_engine,
    decision=decision_engine,
    proactive=proactive_engine,
)

# Étape 19 — Unified Orchestrator binds existing specialists (no duplicate brains)
agi_orchestrator.rebind(
    action=advanced_action_engine,
    memory=memory_personalization_engine,
    decision=decision_engine,
    prediction=command_prediction_engine,
    trust=trust_safety_suite,
    vision=vision_accessibility_suite,
    goals=goal_collaboration_suite,
    creator=creator_intelligence_suite,
    fusion=fusion_intelligence_suite,
    social=social_intelligence_suite,
    multilingual=multilingual_suite,
    correction=self_correction_engine,
    network=jarvis_unified_agent_network,
)

# Étape 20 — Goal & Task Planning Runtime (extend goal_collaboration, no parallel planner)
goal_collaboration_suite.bind(
    memory=memory_personalization_engine,
    correction=self_correction_engine,
    orchestrator=agi_orchestrator,
    decision=decision_engine,
)

from app.adaptive_learning.engine import AdaptiveLearningEngine  # noqa: E402

# Étape 21 — Adaptive Learning (compose Memory — no second preference store)
adaptive_learning_engine = AdaptiveLearningEngine(
    memory=memory_personalization_engine,
    trust=trust_safety_suite,
    prediction=command_prediction_engine,
    decision=decision_engine,
    correction=self_correction_engine,
    goals=goal_collaboration_suite,
    orchestrator=agi_orchestrator,
)

from app.semantic_knowledge.engine import SemanticKnowledgeEngine  # noqa: E402

# Étape 22 — Knowledge & Semantic Understanding (compose Understanding/Intent/Memory/Learning)
semantic_knowledge_engine = SemanticKnowledgeEngine(
    memory=memory_personalization_engine,
    action=advanced_action_engine,
    learning=adaptive_learning_engine,
    decision=decision_engine,
)

from app.system_health.engine import SystemHealthEngine  # noqa: E402

# Étape 23 — Self-Diagnostics & System Health (compose probes — no second monitoring stack)
system_health_engine = SystemHealthEngine(
    orchestrator=agi_orchestrator,
    memory=memory_personalization_engine,
    voice=voice_runtime_manager,
    action=advanced_action_engine,
    decision=decision_engine,
    prediction=command_prediction_engine,
    goals=goal_collaboration_suite,
    learning=adaptive_learning_engine,
    semantic=semantic_knowledge_engine,
    trust=trust_safety_suite,
    vision=vision_accessibility_suite,
    fusion=fusion_intelligence_suite,
    social=social_intelligence_suite,
    creator=creator_intelligence_suite,
    multilingual=multilingual_suite,
    correction=self_correction_engine,
)

from app.resilience.engine import ResilienceEngine  # noqa: E402

# Étape 24 — Resilience / Failover / Continuity (compose System Health)
resilience_engine = ResilienceEngine(
    health=system_health_engine,
    memory=memory_personalization_engine,
)

from app.resource_optimization.engine import ResourceOptimizationEngine  # noqa: E402

# Étape 25 — Resource & Cost Optimization (compose Health + Resilience)
resource_optimization_engine = ResourceOptimizationEngine(
    health=system_health_engine,
    resilience=resilience_engine,
    azure=azure_registry,
)

from app.understanding_fusion.engine import UnderstandingFusionEngine  # noqa: E402

# Étape 26 — Advanced Understanding & Intent Fusion (compose NLU — no second brain)
understanding_fusion_engine = UnderstandingFusionEngine(
    action=advanced_action_engine,
    semantic=semantic_knowledge_engine,
    multilingual=multilingual_suite,
    memory=memory_personalization_engine,
    context=context_engine,
    prediction=command_prediction_engine,
    correction=self_correction_engine,
    optimize=resource_optimization_engine,
)

from app.predictive_intelligence.engine import PredictiveIntelligenceEngine  # noqa: E402

# Étape 27 — Advanced Predictive Intelligence (compose Command Prediction — never auto-exec)
predictive_intelligence_engine = PredictiveIntelligenceEngine(
    prediction=command_prediction_engine,
    understanding=understanding_fusion_engine,
    memory=memory_personalization_engine,
    goals=goal_collaboration_suite,
    social=social_intelligence_suite,
    creator=creator_intelligence_suite,
    optimize=resource_optimization_engine,
    decision=decision_engine,
)

from app.personal_world_model.engine import PersonalWorldModelEngine  # noqa: E402

# Étape 28 — Personal World Model (compose Memory/Goals/Semantic — NOT a second memory)
personal_world_model_engine = PersonalWorldModelEngine(
    memory=memory_personalization_engine,
    semantic=semantic_knowledge_engine,
    goals=goal_collaboration_suite,
    context=context_engine,
    predictive=predictive_intelligence_engine,
    understanding=understanding_fusion_engine,
)

from app.deep_reasoning.engine import DeepReasoningEngine  # noqa: E402

# Étape 29 — Deep Reasoning & Strategic Planning (compose Decision/Goals/Predictive/WM)
deep_reasoning_engine = DeepReasoningEngine(
    decision=decision_engine,
    goals=goal_collaboration_suite,
    predictive=predictive_intelligence_engine,
    world_model=personal_world_model_engine,
    understanding=understanding_fusion_engine,
    optimize=resource_optimization_engine,
    orchestrator=agi_orchestrator,
    action=advanced_action_engine,
    memory=memory_personalization_engine,
)

from app.mission_execution.engine import MissionExecutionEngine  # noqa: E402

# Étape 30 — Mission Execution (compose PlanRuntime/Orchestrator/Reasoning — not a 2nd Action)
mission_execution_engine = MissionExecutionEngine(
    goals=goal_collaboration_suite,
    orchestrator=agi_orchestrator,
    deep_reasoning=deep_reasoning_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    representative=representative_suite,
    resilience=resilience_engine,
    optimize=resource_optimization_engine,
    predictive=predictive_intelligence_engine,
    world_model=personal_world_model_engine,
)

from app.situational_awareness.engine import SituationalAwarenessEngine  # noqa: E402

# Étape 31 — Situational Awareness (compose Context/WM/Mission — not a 2nd Event Bus)
situational_awareness_engine = SituationalAwarenessEngine(
    context=context_engine,
    world_model=personal_world_model_engine,
    mission=mission_execution_engine,
    predictive=predictive_intelligence_engine,
    deep_reasoning=deep_reasoning_engine,
    fusion=fusion_intelligence_suite,
    health=system_health_engine,
    memory=memory_personalization_engine,
    optimize=resource_optimization_engine,
)

from app.proactive_intelligence.engine import ProactiveIntelligenceEngine  # noqa: E402

# Étape 32 — Proactive Intelligence (compose Situational/Predictive — not a 2nd Notification)
# Legacy consciousness.ProactiveEngine remains for Command Prediction only.
proactive_intelligence_engine = ProactiveIntelligenceEngine(
    situational=situational_awareness_engine,
    predictive=predictive_intelligence_engine,
    mission=mission_execution_engine,
    goals=goal_collaboration_suite,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    world_model=personal_world_model_engine,
    trust=trust_safety_suite,
    fusion=fusion_intelligence_suite,
    creator=creator_intelligence_suite,
    social=social_intelligence_suite,
    optimize=resource_optimization_engine,
    health=system_health_engine,
)

from app.multimodal_perception.engine import MultimodalPerceptionEngine  # noqa: E402

# Étape 33 — Multimodal Perception (compose Vision/Understanding/Situational — not 2nd Vision/OCR/Voice)
multimodal_perception_engine = MultimodalPerceptionEngine(
    vision=vision_accessibility_suite,
    understanding=understanding_fusion_engine,
    situational=situational_awareness_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
    world_model=personal_world_model_engine,
    voice=voice_runtime_manager,
    fusion=fusion_intelligence_suite,
    deep_reasoning=deep_reasoning_engine,
    optimize=resource_optimization_engine,
    proactive=proactive_intelligence_engine,
)

from app.user_modeling.engine import UserModelingEngine  # noqa: E402

# Étape 34 — User Modeling (interpret Memory/Learning — not a 2nd Memory/Learning/Profile)
user_modeling_engine = UserModelingEngine(
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    personality=personality_engine,
    proactive=proactive_intelligence_engine,
    multimodal=multimodal_perception_engine,
    situational=situational_awareness_engine,
    understanding=understanding_fusion_engine,
    world_model=personal_world_model_engine,
    multilingual=multilingual_suite,
    creator=creator_intelligence_suite,
    social=social_intelligence_suite,
    fusion=fusion_intelligence_suite,
    vision=vision_accessibility_suite,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
)

from app.research_intelligence.engine import ResearchIntelligenceEngine  # noqa: E402

# Étape 35 — Research Intelligence (compose WebSearch/Semantic/Official — not 2nd Search/RAG)
research_intelligence_engine = ResearchIntelligenceEngine(
    websearch=websearch_engine,
    semantic=semantic_knowledge_engine,
    official=official_knowledge_base,
    memory=memory_personalization_engine,
    world_model=personal_world_model_engine,
    deep_reasoning=deep_reasoning_engine,
    user_model=user_modeling_engine,
    multimodal=multimodal_perception_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
    multilingual=multilingual_suite,
    knowledge_graph=knowledge_graph_engine,
    proactive=proactive_intelligence_engine,
    learning=adaptive_learning_engine,
)

from app.creative_intelligence.engine import CreativeIntelligenceEngine  # noqa: E402

# Étape 36 — Creative Intelligence (orchestrate Creator/Research — not a new LLM / 2nd Creator)
creative_intelligence_engine = CreativeIntelligenceEngine(
    creator=creator_intelligence_suite,
    research=research_intelligence_engine,
    multimodal=multimodal_perception_engine,
    user_model=user_modeling_engine,
    memory=memory_personalization_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
    multilingual=multilingual_suite,
    vision=vision_accessibility_suite,
    deep_reasoning=deep_reasoning_engine,
    fusion=fusion_intelligence_suite,
    proactive=proactive_intelligence_engine,
)

from app.simulation_intelligence.engine import SimulationIntelligenceEngine  # noqa: E402

# Étape 37 — Simulation & Digital Twin (compose WM/Reasoning — not 2nd brain / executor)
simulation_intelligence_engine = SimulationIntelligenceEngine(
    world_model=personal_world_model_engine,
    situational=situational_awareness_engine,
    user_model=user_modeling_engine,
    deep_reasoning=deep_reasoning_engine,
    decision=decision_engine,
    predictive=predictive_intelligence_engine,
    proactive=proactive_intelligence_engine,
    goals=goal_collaboration_suite,
    mission=mission_execution_engine,
    action=advanced_action_engine,
    optimize=resource_optimization_engine,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
    research=research_intelligence_engine,
    creator=creator_intelligence_suite,
    fusion=fusion_intelligence_suite,
    learning=adaptive_learning_engine,
    creative=creative_intelligence_engine,
)

from app.self_healing_intelligence.engine import SelfHealingIntelligenceEngine  # noqa: E402

# Étape 38 — Self-Healing (compose Health/Resilience — not 2nd health/action/security)
self_healing_intelligence_engine = SelfHealingIntelligenceEngine(
    health=system_health_engine,
    resilience=resilience_engine,
    optimize=resource_optimization_engine,
    correction=self_correction_engine,
    mission=mission_execution_engine,
    situational=situational_awareness_engine,
    proactive=proactive_intelligence_engine,
    predictive=predictive_intelligence_engine,
    simulation=simulation_intelligence_engine,
    deep_reasoning=deep_reasoning_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    research=research_intelligence_engine,
)

from app.distributed_intelligence.engine import DistributedIntelligenceEngine  # noqa: E402

# Étape 39 — Distributed Continuity (ONE JARVIS — not 2nd brain/memory/orchestrator)
distributed_intelligence_engine = DistributedIntelligenceEngine(
    orchestrator=agi_orchestrator,
    resilience=resilience_engine,
    mission=mission_execution_engine,
    goals=goal_collaboration_suite,
    situational=situational_awareness_engine,
    memory=memory_personalization_engine,
    context=context_engine,
    world_model=personal_world_model_engine,
    user_model=user_modeling_engine,
    self_healing=self_healing_intelligence_engine,
    simulation=simulation_intelligence_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
    fusion=fusion_intelligence_suite,
    learning=adaptive_learning_engine,
)

from app.situational_reasoning_intelligence.engine import (  # noqa: E402
    SituationalReasoningIntelligenceEngine,
)

# Étape 40 — Situational Reasoning (compose WM28+Situational31 — not 2nd WM/memory/bus)
situational_reasoning_intelligence_engine = SituationalReasoningIntelligenceEngine(
    world_model=personal_world_model_engine,
    situational=situational_awareness_engine,
    context=context_engine,
    memory=memory_personalization_engine,
    distributed=distributed_intelligence_engine,
    deep_reasoning=deep_reasoning_engine,
    user_model=user_modeling_engine,
    goals=goal_collaboration_suite,
    fusion=fusion_intelligence_suite,
    creator=creator_intelligence_suite,
    social=social_intelligence_suite,
    predictive=predictive_intelligence_engine,
    proactive=proactive_intelligence_engine,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
    self_healing=self_healing_intelligence_engine,
)

from app.causal_reasoning_intelligence.engine import (  # noqa: E402
    CausalReasoningIntelligenceEngine,
)

# Étape 41 — Causal Reasoning (compose Decision/Sim/DR/SelfHeal/SR40 — not 2nd engines)
causal_reasoning_intelligence_engine = CausalReasoningIntelligenceEngine(
    situational=situational_reasoning_intelligence_engine,
    world_model=personal_world_model_engine,
    deep_reasoning=deep_reasoning_engine,
    decision=decision_engine,
    simulation=simulation_intelligence_engine,
    self_healing=self_healing_intelligence_engine,
    predictive=predictive_intelligence_engine,
    goals=goal_collaboration_suite,
    action=advanced_action_engine,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
    health=system_health_engine,
)

from app.strategic_planning_intelligence.engine import (  # noqa: E402
    StrategicPlanningIntelligenceEngine,
)

# Étape 42 — Strategic Planning (compose Goals/DR/Mission/Causal — not 2nd Goal/Task/Planner)
strategic_planning_intelligence_engine = StrategicPlanningIntelligenceEngine(
    goals=goal_collaboration_suite,
    deep_reasoning=deep_reasoning_engine,
    mission=mission_execution_engine,
    decision=decision_engine,
    causal=causal_reasoning_intelligence_engine,
    situational=situational_reasoning_intelligence_engine,
    simulation=simulation_intelligence_engine,
    predictive=predictive_intelligence_engine,
    self_healing=self_healing_intelligence_engine,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    trust=trust_safety_suite,
    action=advanced_action_engine,
    orchestrator=agi_orchestrator,
)

from app.knowledge_synthesis_intelligence.engine import (  # noqa: E402
    KnowledgeSynthesisIntelligenceEngine,
)

# Étape 43 — Knowledge Synthesis (compose Research35/Semantic22 — not 2nd search/knowledge)
knowledge_synthesis_intelligence_engine = KnowledgeSynthesisIntelligenceEngine(
    research=research_intelligence_engine,
    semantic=semantic_knowledge_engine,
    causal=causal_reasoning_intelligence_engine,
    strategic=strategic_planning_intelligence_engine,
    decision=decision_engine,
    situational=situational_reasoning_intelligence_engine,
    multilingual=multilingual_suite,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    trust=trust_safety_suite,
    action=advanced_action_engine,
    orchestrator=agi_orchestrator,
)

from app.knowledge_graph_intelligence.engine import (  # noqa: E402
    KnowledgeGraphIntelligenceEngine,
)

# Étape 44 — Knowledge Graph (compose Semantic22/WM28 — not 2nd KG/Memory/WM)
knowledge_graph_intelligence_engine = KnowledgeGraphIntelligenceEngine(
    semantic=semantic_knowledge_engine,
    world_model=personal_world_model_engine,
    research=knowledge_synthesis_intelligence_engine,
    causal=causal_reasoning_intelligence_engine,
    strategic=strategic_planning_intelligence_engine,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    trust=trust_safety_suite,
    situational=situational_reasoning_intelligence_engine,
    decision=decision_engine,
    action=advanced_action_engine,
    orchestrator=agi_orchestrator,
)

from app.anticipation_intelligence.engine import (  # noqa: E402
    AnticipationIntelligenceEngine,
)

# Étape 45 — Anticipation (compose Predictive27/Command18/KG44 — not 2nd predictor)
anticipation_intelligence_engine = AnticipationIntelligenceEngine(
    predictive=predictive_intelligence_engine,
    command_prediction=command_prediction_engine,
    proactive=proactive_intelligence_engine,
    knowledge_graph=knowledge_graph_intelligence_engine,
    causal=causal_reasoning_intelligence_engine,
    strategic=strategic_planning_intelligence_engine,
    simulation=simulation_intelligence_engine,
    research=knowledge_synthesis_intelligence_engine,
    world_model=personal_world_model_engine,
    situational=situational_reasoning_intelligence_engine,
    health=system_health_engine,
    creator=creator_intelligence_suite,
    social=social_intelligence_suite,
    decision=decision_engine,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
    action=advanced_action_engine,
    orchestrator=agi_orchestrator,
)

from app.mission_orchestration_intelligence.engine import (  # noqa: E402
    MissionOrchestrationIntelligenceEngine,
)

# Étape 46 — Mission Orchestration (compose Mission30/Strategic42/Anticipation45 — not 2nd mission)
mission_orchestration_intelligence_engine = MissionOrchestrationIntelligenceEngine(
    mission=mission_execution_engine,
    strategic=strategic_planning_intelligence_engine,
    anticipation=anticipation_intelligence_engine,
    action=advanced_action_engine,
    goals=goal_collaboration_suite,
    orchestrator=agi_orchestrator,
    causal=causal_reasoning_intelligence_engine,
    knowledge_graph=knowledge_graph_intelligence_engine,
    research=knowledge_synthesis_intelligence_engine,
    world_model=personal_world_model_engine,
    situational=situational_reasoning_intelligence_engine,
    decision=decision_engine,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    trust=trust_safety_suite,
    optimize=resource_optimization_engine,
)

from app.evolution_intelligence.engine import (  # noqa: E402
    EvolutionIntelligenceEngine,
)

# Étape 47 — Evolution (compose Learning/Correction/Health/Optimize — not 2nd learning; no code auto-edit)
evolution_intelligence_engine = EvolutionIntelligenceEngine(
    learning=adaptive_learning_engine,
    correction=self_correction_engine,
    health=system_health_engine,
    optimize=resource_optimization_engine,
    self_healing=self_healing_intelligence_engine,
    anticipation=anticipation_intelligence_engine,
    mission=mission_orchestration_intelligence_engine,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
    knowledge_graph=knowledge_graph_intelligence_engine,
)

from app.universal_research_intelligence.engine import (  # noqa: E402
    UniversalResearchIntelligenceEngine,
)

# Étape 48 — Universal Research (compose KS43/Research35/KG44 — not 2nd knowledge/research/KG)
universal_research_intelligence_engine = UniversalResearchIntelligenceEngine(
    synthesis=knowledge_synthesis_intelligence_engine,
    research=research_intelligence_engine,
    knowledge_graph=knowledge_graph_intelligence_engine,
    semantic=semantic_knowledge_engine,
    decision=decision_engine,
    correction=self_correction_engine,
    learning=adaptive_learning_engine,
    optimize=resource_optimization_engine,
    evolution=evolution_intelligence_engine,
    orchestrator=agi_orchestrator,
    trust=trust_safety_suite,
    memory=memory_personalization_engine,
)

from app.relational_understanding_intelligence.engine import (  # noqa: E402
    RelationalUnderstandingIntelligenceEngine,
)

# Étape 49 — Relational Understanding (compose KG44/Semantic22/Causal41 — not 2nd KG/Semantic)
relational_understanding_intelligence_engine = RelationalUnderstandingIntelligenceEngine(
    knowledge_graph=knowledge_graph_intelligence_engine,
    semantic=semantic_knowledge_engine,
    causal=causal_reasoning_intelligence_engine,
    context=context_engine,
    understanding=understanding_fusion_engine,
    research=universal_research_intelligence_engine,
    social=social_intelligence_suite,
    mission=mission_orchestration_intelligence_engine,
    correction=self_correction_engine,
    memory=memory_personalization_engine,
    trust=trust_safety_suite,
    world_model=personal_world_model_engine,
)

from app.scenario_simulation_intelligence.engine import (  # noqa: E402
    ScenarioSimulationIntelligenceEngine,
)

# Étape 50 — Scenario Simulation (compose Sim37/Anticipation45/Decision — not 2nd sim/decision/predict)
scenario_simulation_intelligence_engine = ScenarioSimulationIntelligenceEngine(
    simulation=simulation_intelligence_engine,
    anticipation=anticipation_intelligence_engine,
    predictive=predictive_intelligence_engine,
    decision=decision_engine,
    action=advanced_action_engine,
    relational=relational_understanding_intelligence_engine,
    causal=causal_reasoning_intelligence_engine,
    strategic=strategic_planning_intelligence_engine,
    trust=trust_safety_suite,
    mission=mission_orchestration_intelligence_engine,
    goals=goal_collaboration_suite,
    optimize=resource_optimization_engine,
    memory=memory_personalization_engine,
    learning=adaptive_learning_engine,
    creator=creator_intelligence_suite,
    fusion=fusion_intelligence_suite,
    world_model=personal_world_model_engine,
    orchestrator=agi_orchestrator,
)
