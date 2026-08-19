# Étape 46 — Autonomous Goal & Mission Execution

**Canon :** `jarvis_core` — `app/mission_orchestration_intelligence/`  
Orchestrateur : UNDERSTAND → PLAN → PREDICT → EXECUTE → VERIFY → RECOVER → LEARN.  
**Réutilise** Mission Execution (30), Strategic (42), Anticipation (45), Action, Goals/PlanRuntime, Orchestrator, Causal, KG, Research, World, Decision, Memory, Learning, Trust.  
**Pas** un second Mission / Goal / Action / Planning / Task / Multi-Agent engine.  
HITL obligatoire pour actions sensibles · predict/plan ≠ act · LLM optionnel · local-first.

**FUNET :** `JarvisClient.missionOrchestration*` uniquement.

## API

`POST /v1/jarvis/mission-orchestration/*` — status, create, approve, start, tick, pause, resume, cancel, recover, progress, compare, summarize, history, assist

Legacy Étape 30 : `/v1/jarvis/mission/*` préservé.

Rapport : `ETAPE_46_MISSION_ORCHESTRATION_RAPPORT.md` — **VALIDÉE** (pytest + probe `:8022` + Flutter host + FUNET web).
