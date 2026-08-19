# Étape 24 — Resilience, Failover & Continuity Engine

**Canon :** `jarvis_core` — moteur dans `app/resilience/`, compose `system_health` (Étape 23).

**FUNET :** client mince uniquement (`JarvisClient.resilience*`) — pas de second moteur de résilience dans l’host.

## Objectif

Isoler les pannes, circuit breakers, failover autorisé, journal d’opérations (exactly-once), queues / DLQ, continuité de session, resync FUNET ↔ Core, sans contourner Trust & Safety.

## API

Préfixe : `POST /v1/jarvis/resilience/*`  
Port live typique : `127.0.0.1:8021`

## Séparation

| JARVIS Core | FUNET |
|-------------|-------|
| Resilience Engine | UI / messages / reconnexion visuelle |
| Circuit / failover / journal | Affichage états |
| Resync contrôlé | hostState + révision |

Voir `ETAPE_24_RESILIENCE_RAPPORT.md`.
