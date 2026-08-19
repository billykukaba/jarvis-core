# Étape 19 — Multi-Agent Internal System (Unified Orchestrator)

**Port live :** `127.0.0.1:8016`

## Anti-doublon

Extension de `app/agi_orchestrator/` (stub CRUD → Unified Orchestrator).

| Conservé comme metadata | Rôle |
|-------------------------|------|
| `jarvis_unified_agent_network` | topologie / IDs (pas un 2e cerveau) |
| `multi_agent_coordinator` | squads metadata legacy |

**Spécialistes = adapters** vers moteurs déjà existants (Action, Memory, Decision, Prediction, Trust, Vision, …).

## Règles

- Un seul JARVIS (pas de multi-personnalités)
- Agent → Orchestrator → Agent (pas de mesh libre)
- Trust & Safety avant Action
- `autoApplied=false` · pas de LLM payant
- Isolation des erreurs

## API

- `POST /v1/jarvis/orchestrate/plan`
- `POST /v1/jarvis/orchestrate/run`
- `POST /v1/jarvis/orchestrate/assist`
- `POST /v1/jarvis/orchestrate/status`

Les commandes FUNET (`process_funet_command`) passent aussi par l'orchestrateur.
