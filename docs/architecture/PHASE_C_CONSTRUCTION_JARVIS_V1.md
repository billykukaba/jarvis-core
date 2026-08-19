# Phase C — Construction JARVIS V1

**Interne.** Suivre Tomes 0, 5, 6 (**validé**), 7, 8.  
Ne pas coder les 12 piliers en parallèle.

## Statut

| Phase | Contenu | État |
|-------|---------|------|
| **C.1** Fondation (Core, context, communication, config) | Stabilisée | **OK** |
| **C.2** Intelligence Layer + **Unified Intelligence** | ST-001 + façade unique | **OK (unification)** |
| C.3 Memory & Personalization | Enrichir ST-002 | Suivante |
| C.4 Voice First Runtime | Enrichir ST-003 | Après C.3 |
| C.5 Action Engine FUNET | Bridges live + voix/UI | Après C.4 |
| C.6 Agents (un par un) | ST-004… puis préparés | Après C.5 |

## C.1 — Réalisé

- Restauration chemins produit vidés : `lib/core/jarvis/context_engine.dart`, `jarvis_models.dart`, `jarvis_action_executor.dart`, mic widgets ; `FunetApiEndpoints`.
- Core utilise le **contexte** (`expandedText` / goals) dans `JarvisCore.handle`.
- `ContextManager.attachMemory` propage vers `ContextAnalyzer`.
- Alignement **profil** : `JarvisPreparedAction.openProfile` + Reasoning / ActionEngine Core.
- Follow-up « Ferme-le » : préparation fermeture (sans fausse ouverture).
- Tests : `test/jarvis/jarvis_core_test.dart` étendu.

## C.2 — Unification (réalisé)

- Doc : `JARVIS_UNIFIED_INTELLIGENCE_ARCHITECTURE.md`
- Entrée unique : `JarvisUnifiedIntelligence.respond` (réutilise `IntelligenceLayer`, pas de 2e cerveau)
- Capacités internes via `AgentOrchestrator` + mémoire/contexte partagés
- Voix unique : `ResponseStrategy.toJarvisVoice`
- Intentions enrichies (Flow / Fusion / audience / live)
- Tests : `test/jarvis/unified_intelligence_test.dart`

## Étape 1 — Core + UIC (réalisé)

Voir `ETAPE_1_JARVIS_CORE_UNIFIED.md`. Entrée officielle : **`JarvisCore.interact`**. Identity + ActionGateway + JarvisOrchestrator (façades). Suites Memory/Voice non développées (slots préparés).

## Config générale

| Config | Emplacement |
|--------|-------------|
| API Jarvis (Web / émulateur / device) | `lib/core/network/funet_api_endpoints.dart` + `JARVIS_API_BASE_URL` |
| Azure Speech | `lib/jarvis/integrations/azure/` + dart-define |

## Prochaine étape

**C.3** — Memory & Personalization (ST-002), sans mémoire séparée par capacité.  
Dialogue : préférer `JarvisUnifiedIntelligence.respond` (voir `JARVIS_UNIFIED_INTELLIGENCE_ARCHITECTURE.md`).
