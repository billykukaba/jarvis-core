# Étape 25 — Intelligent Resource & Cost Optimization Engine

**Canon :** `jarvis_core` — `app/resource_optimization/`  
Compose : System Health (23) + Resilience (24) + `azure_registry` (abstraction).

**FUNET :** client mince `JarvisClient.optimize*` uniquement.

## Objectif

Local-first · réduction appels Azure inutiles · cache · coût observé (sans inventer de prix) · pas de LLM payant · pas de modification facturation.

## API

Préfixe : `POST /v1/jarvis/optimize/*`  
Port live : `127.0.0.1:8022`

Voir `ETAPE_25_RESOURCE_OPTIMIZATION_RAPPORT.md`.
