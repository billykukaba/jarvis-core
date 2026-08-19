# Étape 21 — Adaptive Learning — Rapport

## Validation

**Étape 21 — VALIDÉE** (après tests live).

## Architecture

```
FUNET UI (liste / oublier / accepter)
        ↓ JarvisClient.learning*
POST /v1/jarvis/learning/*
        ↓
AdaptiveLearningEngine
  └─ AdaptiveLearningCore
        ↓ compose only
MemoryPersonalizationEngine  ← source de vérité unique
        ↕ bridges
SelfCorrection · Prediction · Decision · Goals · Orchestrator · Trust
```

| Capacité | Mécanisme |
|----------|-----------|
| Explicite | `explicit` / assist « souviens-toi » → registry + `intent.alias.*` |
| Implicite | `observe` — 1 hit ≤ 0.22 conf ; promote ≥ 3 hits |
| Correction | bridge Self Correction + registry |
| Prediction / Decision / Goal | feedback + soft rank / preferred / recent_types |
| Routage multi-agent | hints Memory — **Safety toujours forcé** |
| Temporaire | `expiresAt` + purge à la lecture |
| Oubli / explication | forget + explain (jamais inventé) |

## Doublons

| Trouvé | Action |
|--------|--------|
| `app/learning/` skills | **Non** utilisé comme Adaptive Learning |
| `learning_tracker` / `planner` / `meta_learning` | Conservés legacy — **pas** le contrat host |
| Second store préférences | **Non créé** |
| MemoryPersonalization | **Réutilisé** |
| Feedback domain (prediction/correction/…) | **Ponts** vers Memory |

## Sécurité

- Refus regex + Trust priority : contourner / désactiver safety / réécrire code
- `consentStore` obligatoire pour persister
- `autoApplied=false` · `neverRewriteCode=true`
- Pas de LLM payant

## Tests

| Suite | Résultat |
|-------|----------|
| pytest `test_adaptive_learning_etape21.py` | **18 passed** |
| Live probe `:8018` | **8/8 OK** (fix print Unicode → `ensure_ascii`) |
| Flutter client Étape 21 | **passed** |
| `flutter build web` (`:8018`) | **OK** |
| `flutter run -d chrome` | **lancé** |

## Performance

- Assist / explicit learn : typiquement **&lt; 200 ms**
- Pas d’apprentissage lourd sur le chemin critique commande

## Validation finale

# ÉTAPE 21 — VALIDÉE

## Port

`127.0.0.1:8018`
