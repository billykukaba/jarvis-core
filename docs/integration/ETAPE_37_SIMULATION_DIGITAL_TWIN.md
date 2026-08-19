# Étape 37 — Autonomous Simulation & Digital Twin Intelligence

**Canon :** `jarvis_core` — `app/simulation_intelligence/`  
Orchestrateur : snapshot → scenarios → simulate → risk/cost → compare → explain → user decision → Action handoff.  
**Réutilise** World Model (28), Deep Reasoning what-if (29), Decision, Predictive, Optimize, Goals, Action.  
**Pas** un second Reasoning / World Model / Goal / Action engine.  
Simulation ≠ exécution. Prédiction ≠ certitude.

**FUNET :** `JarvisClient.simulation*` uniquement (façade HTTP).

## API

`POST /v1/jarvis/simulation/*`

Rapport : `ETAPE_37_SIMULATION_DIGITAL_TWIN_RAPPORT.md`
