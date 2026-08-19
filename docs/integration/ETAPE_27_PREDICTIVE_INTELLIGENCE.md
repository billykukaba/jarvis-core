# Étape 27 — Advanced Predictive Intelligence

**Canon :** `jarvis_core` — `app/predictive_intelligence/`  
Compose : Command Prediction (18), Understanding Fusion (26), Goals, Social, Creator, Resource Optimization.

**FUNET :** `JarvisClient.predictive*` uniquement — pas de moteur prédictif local.

## API

`POST /v1/jarvis/predictive/*` (distinct de `/v1/jarvis/prediction/*` Étape 18)  
Port live : `0.0.0.0:8000`

## Règles

- Prédiction ≠ certitude ≠ exécution
- Jamais d’action sensible automatique
- Silence si confiance trop faible
- Pas de LLM payant

Voir `ETAPE_27_PREDICTIVE_INTELLIGENCE_RAPPORT.md`.
