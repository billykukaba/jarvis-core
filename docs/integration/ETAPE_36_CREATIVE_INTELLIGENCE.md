# Étape 36 — Creative Intelligence & Generative Creation Engine

**Canon :** `jarvis_core` — `app/creative_intelligence/`  
Orchestrateur créatif (pas un nouveau LLM) : plan → generate/variants → QC → draft → preview → approval → Action Engine.  
**Réutilise** Creator Intelligence (`/v1/jarvis/creator/*`), Research (35), Multimodal, User Model, Trust.  
**Pas** un second Creator / Image / Video / Multimodal engine.

**FUNET :** `JarvisClient.creative*` uniquement (façade HTTP).

## API

`POST /v1/jarvis/creative/*`

Rapport : `ETAPE_36_CREATIVE_INTELLIGENCE_RAPPORT.md`
