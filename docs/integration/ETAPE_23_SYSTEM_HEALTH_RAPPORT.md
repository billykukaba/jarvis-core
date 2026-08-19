# Étape 23 — Self-Diagnostics & System Health — Rapport

## Validation

**Étape 23 — VALIDÉE** (après tests live).

## Architecture

```
FUNET UI → JarvisClient.health*
        ↓
POST /v1/jarvis/health/*
        ↓
SystemHealthEngine
  ├─ Heartbeat léger sur composants registry
  ├─ Error model + correlation / root cause
  ├─ Recover + idempotency (anti-doublon)
  ├─ Fallback / degraded / Safe Mode
  ├─ Latency + resources (hints)
  └─ Lien FUNET + compatibilité API
GET /health · GET /v1/jarvis/status  ← liveness inchangé
```

## Doublons

| Trouvé | Action |
|--------|--------|
| `self_monitoring_engine` CRUD | **Non** promu host |
| `system_intelligence_hub` / runtime managers | Legacy stubs — **non** utilisés |
| `correction/diagnose` | Conservé (actions) — **composé** conceptuellement |
| `/health` liveness | **Conservé** |
| Nouveau stack Prometheus | **Non créé** |

## Incidents simulés

| Scénario | Détection | Résultat |
|----------|-----------|----------|
| Vision degraded | DEGRADED | OPEN_CHAT OK |
| Trust critical | Safe Mode | CREATE_POST bloqué, OPEN_HOME OK |
| Timeouts multi | Corrélation dépendance | root cause |
| Recover idempotent | duplicateBlocked | pas de double action |
| FUNET disconnect | message utilisateur | reconnect → OK |
| Latence 5s | anomaly | diagnostic |
| Voice incompréhensible | neverSilent | reformulation |

## Sécurité

- Safe Mode si Trust critique
- Pas de contournement Trust
- `neverRewriteCode` / `neverModifySecurityRules`
- Pas de LLM payant

## Performance

Heartbeat typiquement **&lt; 500 ms** ; probes légers (pas de polling lourd).

## Tests

| Suite | Résultat |
|-------|----------|
| pytest `test_system_health_etape23.py` | **18 passed** |
| Live probe `:8020` | **8/8 OK** |
| Flutter client Étape 23 | **passed** |
| `flutter build web` (`:8020`) | **OK** |

## Validation finale

# ÉTAPE 23 — VALIDÉE

## Port

`127.0.0.1:8020`
