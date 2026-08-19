# Étape 24 — Resilience, Failover & Continuity — Rapport

## Validation

**Étape 24 — VALIDÉE** (après tests live).

## Architecture

```
FUNET UI → JarvisClient.resilience*
        ↓
POST /v1/jarvis/resilience/*
        ↓
ResilienceEngine (façade)
  └─ ResilienceCore
       ├─ Isolation + cascade prevention
       ├─ Circuit breaker CLOSED / OPEN / HALF-OPEN
       ├─ Failover prioritisé (local → OS → config → cloud autorisé)
       ├─ Voice continuity (fallback / text_only)
       ├─ Operation journal + exactly-once
       ├─ Queue + retry/backoff + dead-letter
       ├─ Session save/restore (never blind replay)
       ├─ Resync versionné + conflit host/core
       ├─ Network events (never silent)
       ├─ Pressure / bulkhead (déféré learning)
       └─ can_execute → System Health (Trust / Safe Mode)
SystemHealthEngine (Étape 23)  ← composé, non dupliqué
```

## Doublons

| Trouvé | Action |
|--------|--------|
| System Health recover / idempotency / safe mode | **Réutilisé** via compose |
| `/health` liveness | **Conservé** |
| Second circuit breaker stack | **Non créé** — un seul dans Resilience |
| Queue parallèle host | **Non créée** — file unique Core |
| Second cerveau FUNET | **Non** — client mince uniquement |

## Scénarios de panne

| Scénario | Réaction | Résultat |
|----------|----------|----------|
| Vision isolée | isolate + continueOthers | cascade empêchée |
| Trust critique | can_execute via Health | CREATE_POST bloqué |
| 3 erreurs circuit | CLOSED→OPEN→HALF-OPEN | récupération contrôlée |
| Failover Azure sans consent | refused | privacy OK |
| Perte réseau + retry même clé | duplicateBlocked | pas de double action |
| Restart session | restore + neverBlindReplay | continuité |
| Reload FUNET | resync revision | conflit détecté |
| Queue force_fail | retries → DLQ | non-blocage |
| Étape partielle | compensate | état cohérent |
| Pression ressources | learning différé | priorité user |
| Voice down | text_only | neverPretendSpoken |
| Recovery | resolve + heartbeat | HEALTHY |

## Sécurité

- Aucun contournement Trust / auth / permissions
- Failover cloud refusé sans `allowExternal` + `consentExternal`
- Safe Mode via System Health
- `neverBypassTrust` / `neverBypassPrivacy` / `noPaidLLM`
- `autoApplied=false`

## Performance

- Status overhead typiquement **&lt; 400 ms** (test local)
- Pas de polling lourd en mode normal
- Retries uniquement sur file / échecs contrôlés

## Tests

| Suite | Résultat |
|-------|----------|
| pytest `test_resilience_etape24.py` | **18 passed** |
| Live probe `:8021` | **10/10 OK** |
| Flutter client Étape 24 | **passed** |
| `flutter build web` (`:8021`) | **OK** (voir build) |

Correction : exactly-once sur `begin` bloquait aussi `in_progress` / `partial` (pas seulement `completed`).

## Validation finale

# ÉTAPE 24 — VALIDÉE

## Port

`127.0.0.1:8021`
