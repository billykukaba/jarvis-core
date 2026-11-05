"""
FUNET Fusion product intelligence + Action + Memory/Security/Recap
+ Universal Context (Phase 10)

(not context_fusion_engine)

## Phases

7 — specialized agents + FusionOrchestrator
8 — Action Layer / Automation / multi-agent execution
9 — Memory / Security / Permissions / Recap
10 — Universal Context + Bridge contracts + final integration

## Privacy levels

PRIVATE · SHARED · SESSION · PERSISTENT

PRIVATE never auto-promotes to SHARED. Cross-user private recall is denied.

## Universal Context (adapter — NOT a new ContextEngine)

Surfaces (Home / Flow / Chat / Fusion / Moi / …)
→ ContextEngine UserContext
→ FusionUniversalContextBuilder
→ FusionSessionSnapshot enrichment
→ Agents / Action Layer

Tracked per user: active surface + active fusion_id (context switching).

## Reused (no duplicates)

- MemoryEngine (long-term / private user-scoped)
- FusionSessionStore (ephemeral session facts only — not a MemoryEngine)
- ConversationIntelligenceEngine (summary records)
- ContextEngine (universal user context — adapted, not forked)
- FusionSafetyPermissionAgent + FusionPermissionGate matrix
- AutonomousActionEngine / SchedulerEngine (automation persistence)
- OmniSecurityManagerEngine available for policy records (optional)

## Recap levels

QUICK · STANDARD · DETAILED → `FusionRecap` for FUNET display

## API

- `POST /fusion_action/context` — Universal Fusion Context
- `POST /fusion_action/recap`
- `GET /fusion_action/permissions/matrix`
- `POST /fusion_action/orchestrate` · `/plan` · `/execute` · `/intent`
- `POST /fusion_action/events` · `/automations` …

FUNET bridge client: `lib/omni/agents/fusion/fusion_core_client.dart`

## Voice + Text

Same pipeline: utterance → Intent → Context → Orchestrator → Agents → Action → Result.
No parallel voice architecture. STT/TTS remain platform contracts when not live.

## Tests

```
python -m unittest tests.test_fusion_action_engine tests.test_fusion_orchestrator_phase7 tests.test_fusion_action_layer_phase8 tests.test_fusion_phase9_memory_security_recap tests.test_fusion_phase10_final -v
```
"""
