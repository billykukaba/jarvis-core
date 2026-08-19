# Étape 39 — Distributed Intelligence & Continuity Engine

**Canon :** `jarvis_core` — `app/distributed_intelligence/`  
Orchestrateur de continuité : une seule identité JARVIS à travers surfaces, tâches, agents, sessions.  
**Réutilise** AGI Orchestrator (19), Resilience (24), Mission (30), Situational (31), Memory, Self-Healing (38).  
**Pas** un second cerveau / memory / orchestrator / event bus / action engine.

**FUNET :** `JarvisClient.distributed*` uniquement (façade HTTP).

## API

`POST /v1/jarvis/distributed/*`

Rapport : `ETAPE_39_DISTRIBUTED_INTELLIGENCE_RAPPORT.md`
