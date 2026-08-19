# Rapport — Étape 13 Advanced Understanding Engine

**Date :** 2026-08-07  
**Serveur live :** `127.0.0.1:8010`

## Conclusion

**Étape 13 validée.** Aucun doublon de cerveau NLU.
Amélioration du chemin existant Action Engine + Understanding preprocess.
FUNET = client mince. Latences ~0–1 ms. Clarification jamais silencieuse.

| Critère | Statut |
|---------|--------|
| Pas de doublon | Oui |
| Ancien système amélioré | Oui |
| Erreurs vocales / écrites | Oui (`chate`, `msg`) |
| Intentions naturelles | Oui |
| Jamais silencieux | Oui (CLARIFY + options) |
| Confiance high/medium/low | Oui |
| Alias Memory (consent) | Oui |
| Performances | Oui |
| Tests réels | Oui |

---

## JARVIS Core — fichiers modifiés / créés

### Créés
- `app/action_engine/understanding.py` — Advanced Understanding Engine
- `tests/test_understanding_etape13.py`
- `scripts/etape13_understanding_probe.py`
- `docs/integration/ETAPE_13_UNDERSTANDING.md`
- `docs/integration/ETAPE_13_UNDERSTANDING_RAPPORT.md`

### Améliorés
- `app/action_engine/engine.py` — preprocess + confidence gate + CLARIFY
- `app/action_engine/router.py` — `/v1/jarvis/understanding/*`
- `app/action_engine/schemas.py` — contrats Understanding
- `app/action_engine/__init__.py`
- `app/hosts/funet/feature_catalog.py` — paraphrases / nouveautés
- `app/main.py` — montage router
- `app/public_api/schemas.py` — contrat public
- Tests legacy UNKNOWN → CLARIFY (etape3/45, jarvis_command)

### Architecture finale

```
Utilisateur (voix/texte)
  → Speech/Text
  → Core turn / actions/resolve / understanding/*
  → AdvancedUnderstandingEngine.prepare
  → AdvancedActionEngine.match
  → Action / CLARIFY / confirmation
  → FUNET exécute
```

---

## FUNET

- `JarvisUnderstandingAssistResponse`
- Client : `understandingAnalyze` / `Resolve` / `Assist` / `Learn`
- Test client : **passed**
- `flutter build web` contre `:8010` : **OK**

---

## Tests

| Preuve | Résultat |
|--------|----------|
| pytest understanding | **13 passed** |
| pytest action + voice regression | **39 passed** (lot) |
| Probe live `:8010` | **7/7 PASS** |
| Flutter client | **passed** |
| FUNET Web build | **OK** |

### Scénarios prouvés
- Exact : `ouvre chat`
- ASR : `ouvre le chate` → OPEN_CHAT
- Abrév : `envoy moi mes msg` → OPEN_CHAT
- Naturel : messages / discussions / conversations
- Intent : `je veux voir les nouveautés` → OPEN_DISCOVER
- Incomplet : `ouvre` → CLARIFY
- Nonsense → CLARIFY options (never silent)
- Deixis `ouvre ça` + focusAction
- Learn alias + consentStore
- Fix fuzzy : stopwords (`mes` ne devient plus `mets`)

---

## Erreurs trouvées et corrigées

1. Fuzzy `mes` → `mets` : stopwords + cutoff 0.78 + min length 4
2. Tests legacy attendant `UNKNOWN` : mis à jour vers CLARIFY (comportement voulu Étape 13)

## Étape 13 : **VALIDÉE**
