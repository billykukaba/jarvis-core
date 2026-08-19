# Étape 26 — Advanced Understanding & Intent Fusion

**Canon :** `jarvis_core` — `app/understanding_fusion/`  
Compose : `action_engine` (understanding + intent), `semantic_knowledge`, multilingual, memory, prediction (hints), correction, resource optimization.

**FUNET :** client mince `JarvisClient.understandingFusion*` uniquement — pas de NLU local.

## API

`POST /v1/jarvis/understanding-fusion/*`  
Port live (brief) : `0.0.0.0:8000`

## Règles

- Jamais d’exécution d’action dans ce moteur
- Pas de LLM payant
- Clarification / never silent
- Pas de second cerveau NLU

Voir `ETAPE_26_UNDERSTANDING_FUSION_RAPPORT.md`.
