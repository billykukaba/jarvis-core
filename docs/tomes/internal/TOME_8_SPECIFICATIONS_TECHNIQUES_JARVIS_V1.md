# TOME 8 — Spécifications Techniques Complètes de JARVIS V1

## Statut

**Interne — Confidentiel**

Ce document est l’**unique référence technique de développement** de JARVIS V1 dans FUNET.

Il complète :

| Tome | Rôle | Emplacement |
|------|------|-------------|
| **Tome 0** | Confidentialité / droits utilisateur | Politique produit (référencée ; ne pas exposer en knowledge public) |
| **Tome 5** | Identité, comportement, Human-in-the-Loop | `docs/jarvis/Tome_5_Bible_Fonctionnement_JARVIS.md` |
| **Tome 6** | Architecture fonctionnelle (12 piliers) | `docs/jarvis/bible/TOME_6_ARCHITECTURE_FONCTIONNELLE_JARVIS_V1.md` |
| **Tome 7** | Architecture système (communications, cycle, permissions) | `docs/jarvis/bible/TOME_7_ARCHITECTURE_SYSTEME_JARVIS_V1.md` — **plan de construction** ; respecter avant d’enrichir les piliers |

---

# Mission du Tome 8

Définir précisément **quoi** construire, **comment**, **comment les modules communiquent**, **comment tester**, **maintenir** et **évoluer** JARVIS — sans doublon, sans casser FUNET, avec parité Web + Mobile.

---

# Règles permanentes (Cursor / développeur)

1. Analyser FUNET + `lib/jarvis/` avant toute création.
2. Vérifier qu’un module / structure n’existe pas déjà.
3. Aucun doublon fonctionnel.
4. Réutiliser avant de créer.
5. Ne jamais supprimer une fonctionnalité validée.
6. Ne jamais casser FUNET.
7. Architecture propre, modulaire, évolutive.
8. Chaque élément préparé pour Web et Mobile.
9. Qualité avant vitesse.
10. Suivre l’ordre officiel des piliers / ST ; **un gros module à la fois**.
11. Documenter avant d’implémenter (principe FUNET).
12. Après chaque étape : tests unitaires `test/jarvis/` + analyse ; validation Web **et** Android avant « terminé ».

### Anti-doublons critiques

| Conserver | Ne pas fusionner / remplacer par |
|-----------|----------------------------------|
| `engine/reasoning_engine.dart` (`ReasoningEngine`) | `intelligence/reasoning_engine.dart` (`CognitiveReasoningEngine`) |
| `lib/core/voice/RealtimeConversationEngine` (UI produit) | `JarvisRealtimeConversationEngine` (fondation `lib/jarvis/`) |
| `JarvisVoiceState` (UI) | `VoiceRuntimePhase` (runtime fondation) |
| `engine/ActionEngine` (prepare) | `action/JarvisActionEngine` (exécution / navigation) |
| Flutter Azure Speech (`integrations/azure/`) | Python `jarvis_core/app/azure/` (plateforme séparée) |
| Docs `jarvis/knowledge/*` | Classes `knowledge/public_knowledge.dart` / `internal_knowledge.dart` |

---

# Cartographie ST ↔ piliers ↔ code

| ST | Pilier | État V1 | Emplacement principal | Tests |
|----|--------|---------|------------------------|-------|
| ST-001 | Intelligence Layer | Actif (fondation) | `lib/jarvis/intelligence/` | `test/jarvis/intelligence_layer_test.dart` |
| ST-002 | Memory & Personalization | Actif (fondation) | `lib/jarvis/memory/` + `security/memory_permission.dart` | `test/jarvis/memory_context_test.dart` |
| ST-003 | Voice First Runtime | Actif (fondation) | `voice/` + `conversation/` + `integrations/azure/` | `azure_speech_*`, `voice_runtime_*`, `realtime_conversation_*` |
| ST-004 | Creator Intelligence Suite | Actif (fondation / heuristique) | `agents/creator/` | `creator_engine_test.dart` |
| ST-005 | Fusion Intelligence Suite | Actif (fondation / heuristique) | `agents/fusion/` | `fusion_engine_test.dart` |
| ST-006 | Social Intelligence Suite | Actif (fondation / heuristique) | `agents/social/` | `social_knowledge_engine_test.dart` |
| ST-007 | Vision & Accessibility Suite | Actif (vision fondation ; accessibilité à enrichir) | `agents/vision/` | `vision_engine_test.dart` |
| ST-008 | Goal & Collaboration Engine | **Préparé** | via `planning_engine.dart` + Fusion — pas de package dédié | — |
| ST-009 | Live Multilingual Engine | **Préparé** | pas de moteur dédié — ne pas inventer | — |
| ST-010 | Trust & Safety Engine | Actif (fondation) | `security/` + `knowledge/` + HITL Intelligence | via core / intelligence / agents |
| ST-011 | AI Representative Mode | **Préparé** | hors code V1 | — |
| ST-012 | Learning Engine | **Préparé** | hors code V1 | — |

Orchestration agents : `agents/orchestrator/` + `test/jarvis/agent_orchestrator_test.dart`.  
Noyau + actions FUNET : `core/`, `action/`, `engine/` + `jarvis_core_test.dart`, `action_engine_test.dart`.

---

# Structure obligatoire de chaque ST

Chaque spécification ci-dessous suit :

1. Objectif du module  
2. Architecture interne  
3. Communication  
4. Sécurité  
5. Intégration FUNET  
6. Intégration Azure  
7. Tests  

Légende d’état : **Existe** · **À enrichir** · **Préparé (ne pas coder hors mission)**

---

# ST-001 — Intelligence Layer

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Couche cognitive : comprendre l’intention, raisonner, planifier, décider, formuler une stratégie de réponse. |
| **Responsabilité** | Orchestrer Intention → Cognition → Plan → Décision → Réponse ; déléguer actions sûres à Action Engine / Agent Orchestrator. |
| **Limites** | Ne remplace pas Jarvis Core, Action Engine, agents, ni un LLM cloud. Pas d’exécution auto d’actions sensibles. |

## 2. Architecture interne

**Composants (Existe)** : `IntelligenceLayer`, `IntentionAnalyzer`, `CognitiveReasoningEngine`, `PlanningEngine`, `DecisionEngine`, `ResponseStrategy`.

**Dépendances** : `ContextManager`, `MemoryManager` (si autorisé), `AgentOrchestrator`, `JarvisActionEngine`, `PublicKnowledge`, `PermissionManager`.

**Flux** :

```
Utterance
  → IntentionAnalyzer
  → CognitiveReasoningEngine
  → PlanningEngine
  → DecisionEngine
  → ResponseStrategy
  → [si sûr] AgentOrchestrator / JarvisActionEngine
  → IntelligenceResult
```

## 3. Communication

| Direction | Contrat |
|-----------|---------|
| **Entrées** | `process(utterance, {allowUserMemory, detail})` |
| **Sorties** | `IntelligenceResult` (message, plan, besoin confirmation, refus…) |
| **Événements** | Confirmation publication : `confirmPendingPublish` |
| **API internes** | Sous-engines exposés via layer ; pas d’API HTTP dédiée |

## 4. Sécurité

- HITL pour publication / actions sensibles.  
- Refus sondes internes / texte sensible.  
- Mémoire utilisateur uniquement si `allowUserMemory` + consentement.  
- Séparation public / interne (Tome 0 + Knowledge).

## 5. Intégration FUNET

Navigation via `JarvisActionEngine` + bridges (`FunetRootNavigationBridge`).  
Propositions vocales = équivalent UI (confirmer / annuler).

## 6. Intégration Azure

Aucune directe. Azure Speech / Vision consommés par ST-003 / ST-007 en amont ou via agents.

## 7. Tests

| Type | Cible |
|------|--------|
| Unitaire | `intelligence_layer_test.dart` — intentions, HITL, refus |
| Intégration | Orchestrateur + Action via layer |
| Web / Mobile | Même API Dart ; pas de `dart:html` ; validation manuelle UI confirmation |

---

# ST-002 — Memory & Personalization Engine

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Mémoire appartenant à l’utilisateur : session, préférences consenties, faits système publics. |
| **Responsabilité** | Temporary / User / System + gate de permission ; droit à l’oubli immédiat. |
| **Limites** | Pas de profilage ; pas de persistance privée disque en fondation (`InMemoryMemoryStorage` refuse les writes permanents par défaut). Pas de « mémoire créateur » séparée tant que non validée — préférences créateur = prefs utilisateur autorisées. |

## 2. Architecture interne

**Composants (Existe)** : `MemoryManager`, `TemporaryMemory`, `UserMemory`, `SystemMemory`, `MemoryStorage` / `InMemoryMemoryStorage`, `MemoryPermission`.

**Flux** : demande préférence → `requestUserPreference` → UI/voix confirmation → `confirm` / `deny` → (session) ; oubli → `forgetAllUserData()` / `deleteUserPreference`.

## 3. Communication

| | |
|--|--|
| **Entrées** | clés/valeurs temporaires ; demandes de préférence ; `forgetAllUserData` |
| **Sorties** | `UserMemoryWriteResult`, lectures système filtrées |
| **Événements** | pending consent (`MemoryPermissionRequest`) |
| **API** | façade `MemoryManager` uniquement pour le reste de JARVIS |

## 4. Sécurité

- Consentement explicite avant rétention.  
- Clés interdites (password, token, OTP, conversation privée…).  
- Interne : `denyInternalAccess` / topics internes non exposés.  
- Droit à l’oubli prioritaire (`forgetAllUserData`).

## 5. Intégration FUNET

Réglages confidentialité / profil (Moi) — à brancher UI sans stocker hors consentement.  
Context Analyzer (`context/`) consomme la mémoire temporaire pour références (« Ferme-le », « Change la photo »).

## 6. Intégration Azure

Aucune. Pas d’envoi de mémoire utilisateur vers Azure sans mission + consentement + Tome 0.

## 7. Tests

| Type | Cible |
|------|--------|
| Unitaire | `memory_context_test.dart` — consent, oubli, clés interdites, résolution contexte |
| Intégration | Core + Intelligence avec memory injectée |
| Web / Mobile | Même stockage session ; futur store chiffré mobile = mission dédiée |

---

# ST-003 — Voice First Runtime

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Expérience vocale de référence : écoute, STT, dialogue continu, TTS, interruption, navigation vocale. |
| **Responsabilité** | `VoiceRuntimeManager` orchestre micro, session audio, `VoiceEngine`, conversation, états. |
| **Limites** | Wake Word = stub (`StubWakeWordController`) — pas de ML inventé. Ne remplace pas la boucle UI `lib/core/voice/`. |

## 2. Architecture interne

**Composants (Existe)** :

- Runtime : `VoiceRuntimeManager`, `VoiceStateManager`, `MicrophoneManager`, `AudioSessionManager`, wake stub  
- Voix : `VoiceEngine`  
- Conversation : `JarvisRealtimeConversationEngine`, `SessionManager`, `DialogueManager`, `InterruptionManager`, `ConversationState`  
- Azure Speech : `AzureSpeechConfig`, `AzureAuthManager`, `AzureSpeechClient`, `AzureSpeechToText`, `AzureTextToSpeech`

**Flux** :

```
startSession → mic/audio → listening
  → STT (VoiceEngine) → Conversation → Intelligence → TTS
  → interrupt / mic loss / endSession
```

États : stopped · standby · listening · processing · responding · error.

## 3. Communication

| | |
|--|--|
| **Entrées** | `startSession`, `handleUtterance`, audio bytes (STT), interruptions OS |
| **Sorties** | `VoiceRuntimeStartResult`, tours conversation / TTS |
| **Événements** | mic loss, audio interruption, barge-in logique (`stopSpeaking`) |
| **API** | injectables pour tests ; config Azure via dart-define |

## 4. Sécurité

- Micro fermé hors écoute.  
- Pas de clés dans le code (`AZURE_SPEECH_*`).  
- Mode mock sans secrets.  
- Dialogues : état session seulement (pas de store privé).

## 5. Intégration FUNET

Navigation vocale via Action Engine (Home / Chat / Flow / Profil / recherche).  
UI parallèle : micro, Stop, états voix produit (`JarvisVoiceState`).

## 6. Intégration Azure

| Service | Rôle |
|---------|------|
| Azure Speech STT | Transcription |
| Azure Speech TTS | Synthèse (voix configurable) |
| Auth / region | `AzureAuthManager` + config |

Backend Python Speech (`jarvis_core`) : plateforme séparée — ne pas dupliquer le client Flutter.

## 7. Tests

| Type | Cible |
|------|--------|
| Unitaire | `azure_speech_voice_engine_test.dart`, `voice_runtime_manager_test.dart`, `realtime_conversation_engine_test.dart` |
| Intégration | Runtime → Conversation → Intelligence (mock Azure) |
| Web | Mock / permissions navigateur ; pas de chemins Windows hardcodés |
| Mobile | Permissions micro Android ; clavier / audio n’écrasent pas la barre de saisie UI |

---

# ST-004 — Creator Intelligence Suite

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Accompagner création → amélioration → compréhension du contenu FUNET. |
| **Responsabilité** | `CreatorEngine` + analyse / assistance / contexte créateur. |
| **Limites** | Pas de publication automatique. Pas de second moteur. Sous-produits marketing (Smart Clip, Script Generator, Analytics Narrator, Creator Coach) = **à enrichir / préparés** dans la même suite — ne pas créer de packages parallèles. |

## 2. Architecture interne

| Composant | État |
|-----------|------|
| `CreatorEngine` | Existe |
| `ContentAnalyzer` | Existe |
| `ContentAssistant` | Existe |
| `CreatorContext` | Existe |
| `CreatorFunetBridge` | Existe (noop défaut) |
| Creator Coach / Smart Clip / Script Generator / Analytics Narrator | **Préparé** — étendre `ContentAssistant` / analyzer, pas de nouveau pilier |

**Flux** : Orchestrator → `CreatorEngine` → Analyzer **ou** Assistant → `AgentResult` public-safe.

## 3. Communication

Entrée : `AgentRequest` / utterance routée `CREATOR_*`.  
Sortie : `AgentResult`.  
Peut être appelé par Vision (aide publication + image).

## 4. Sécurité

Memory créateur = prefs utilisateur autorisées seulement.  
Pas de stockage privé de brouillons en fondation.  
HITL avant publish (via Intelligence / Action).

## 5. Intégration FUNET

Publish hub / `FunetPostComposer` / Flow create — via bridge injectable.  
Voix ↔ UI (idée, améliorer description, analyser draft).

## 6. Intégration Azure

Indirecte (Vision pour média ; Speech pour coach vocal). Pas d’Azure Creator dédié inventé.

## 7. Tests

`creator_engine_test.dart` + orchestrateur. Web/Mobile : bridge UI sans bloquer Publish existant.

---

# ST-005 — Fusion Intelligence Suite

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Intelligence Fusion : événements, participants, résumé, aide collaboration. |
| **Responsabilité** | `FusionEngine` + Event / Participant / Analyzer. |
| **Limites** | Pas d’accès messages privés / enregistrements non consentis. Multilingual temps réel = ST-009 (préparé). |

## 2. Architecture interne

**Existe** : `FusionEngine`, `EventManager`, `ParticipantManager`, `FusionAnalyzer`, `FusionFunetBridge` (noop).  
**À enrichir** : assistants de direct, commandes vocales riches, résumé réel post-call.

## 3. Communication

Orchestrator domaine Fusion → `handle(AgentRequest)` → résultat public-safe / permissionné.  
Commandes navigation Fusion restent Action Engine (`goFusion` / onglets).

## 4. Sécurité

Listes participants limitées aux infos autorisées.  
Pas de fuite interne. Memory seulement si autorisé.

## 5. Intégration FUNET

`FusionSetupPage` / `FusionCallPage` — bridges optionnels.  
Voix : crée Fusion, résume, liste participants.

## 6. Intégration Azure

Futur : Communication / Speech pour directs (via plateforme `jarvis_core` ou connecteurs Flutter) — **mission dédiée**, pas de double stack.

## 7. Tests

`fusion_engine_test.dart` + orchestrateur. Web/Mobile : ne casser pas l’UI Fusion existante.

---

# ST-006 — Social Intelligence Suite

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Tendances, insights publics, découverte / analyse communautaire. |
| **Responsabilité** | `SocialKnowledgeEngine` + Trend / ContentInsight / Community. |
| **Limites** | Pas d’accès messages privés. Distinct du Creator (contenu perso) et Fusion. |

## 2. Architecture interne

**Existe** : `SocialKnowledgeEngine`, `TrendAnalyzer`, `ContentInsight`, `CommunityAnalyzer`, bridge noop.  
**À enrichir** : recommandations personnalisées (consentement), découverte créateurs branchée feeds réels.

## 3. Communication

Router Social → engine → `AgentResult` public-safe.  
Données : mocks / heuristiques aujourd’hui ; brancher APIs FUNET (Tendance, Classement) sans dupliquer les écrans.

## 4. Sécurité

Uniquement signaux publics / agrégés.  
Refus demandes privées. Pas de profilage caché (Tome 0).

## 5. Intégration FUNET

Tendance, Classement, Explore — UI existante ; JARVIS oriente / explique.

## 6. Intégration Azure

Optionnel futur (analyse texte Content Safety → ST-010). Pas requis pour la fondation.

## 7. Tests

`social_knowledge_engine_test.dart`. Vérifier non-collision Creator (« analyse mon contenu » vs « tendance »).

---

# ST-007 — Vision & Accessibility Suite

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Compréhension visuelle autorisée + assistance accessibilité. |
| **Responsabilité** | `VisionEngine` + ImageAnalyzer + VisualContext + VisionConnector. |
| **Limites** | Connector Azure Vision = mock fondation. Accessibilité = **à enrichir** (pas inventer un second moteur). Caméra refusée sans permission. |

## 2. Architecture interne

**Existe** : `VisionEngine`, `ImageAnalyzer`, `VisualContext`, `VisionConnector` / `AzureVisionConfig`, bridge.  
**À enrichir** : descriptions accessibilité, guidance UI pour malvoyants, alignement éventuel `lib/core/vision/` (réutiliser, ne pas dupliquer).

## 3. Communication

Demande visuelle → Vision → (optionnel) Creator.  
Entrées : image autorisée / contexte écran ; sorties : description / suggestions public-safe.

## 4. Sécurité

`AZURE_VISION_*` via dart-define uniquement.  
Pas d’upload cloud en mock. Consentement caméra / galerie.

## 5. Intégration FUNET

Flow médias, Publish preview, galerie — UI parallèle voix (« analyse cette image »).

## 6. Intégration Azure

| Service | Rôle |
|---------|------|
| Azure AI Vision (cible) | Analyse image |
| Flutter `VisionConnector` | Client fondation (mock → REST mission) |
| Python `AzureVisionService` | Plateforme `jarvis_core` — ne pas dupliquer dans Flutter |

## 7. Tests

`vision_engine_test.dart` — analyse, permission caméra, mock connector, handoff Creator.

---

# ST-008 — Goal & Collaboration Engine

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Objectifs utilisateur, progression, recommandations, collaborations créateurs. |
| **Responsabilité** | (cible) moteur dédié goals + collab. |
| **Limites** | **Préparé** — aujourd’hui couvert partiellement par `PlanningEngine` + Fusion. **Ne pas créer** le package hors mission dédiée alignée Tomes 7/8. |

## 2. Architecture interne (cible)

Composants préparés : GoalStore (consentement), ProgressTracker, CollaborationMatcher, Recommendations — **réutiliser** Memory (prefs), Intelligence (plan), Fusion (collab live), Social (découverte).

## 3. Communication (cible)

Entrées : objectifs déclarés ; sorties : plans / nudges ; événements : jalons atteints (opt-in).

## 4. Sécurité

Objectifs = données utilisateur sensibles → consentement + oubli. Pas de partage collab sans accord des parties.

## 5. Intégration FUNET

Profil / invitations / Fusion — surfaces existantes.

## 6. Intégration Azure

Non requise en V1 préparée.

## 7. Tests

Quand implémenté : unitaires goals + HITL ; jusqu’alors couverture via `planning_engine` / Fusion tests existants.

---

# ST-009 — Live Multilingual Engine

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Fusion polyglotte : chaque participant entend / lit dans sa langue. |
| **Responsabilité** | Traduction temps réel audio/vidéo, sous-titres, TTS multilingue, sync voix/langue, Mode Polyglotte. |
| **Limites** | **Préparé — ne pas implémenter hors mission dédiée.** Aucun moteur dans `lib/jarvis/` aujourd’hui. |

## 2. Architecture interne (cible)

Pipeline : audio piste → STT langue source → Translator → TTS / sous-titres langue cible → sync session Fusion.  
Réutiliser ST-003 (Speech) + éventuel Translator Azure (`jarvis_core/app/azure`) — **un** chemin officiel après validation.

## 3. Communication (cible)

Entrées : flux Fusion + langue préférée (Memory consentie).  
Sorties : pistes traduites / captions.  
Événements : changement langue, latence, fallback.

## 4. Sécurité

Pas de conservation des conversations traduites sans consentement.  
Séparation flux public salle vs messages privés.

## 5. Intégration FUNET

Fusion call UI — sélecteur de langue ; sous-titres accessibles.

## 6. Intégration Azure

| Service | Rôle |
|---------|------|
| Speech STT/TTS | Entrée / sortie vocale |
| Azure Translator | Texte intermédiaire |
| Communication (opt.) | Transport salles |

## 7. Tests

À définir en mission : latence, sync, fallback mock, Web + Android audio.

---

# ST-010 — Trust & Safety Engine

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Confiance, modération, transparence, validation actions sensibles. |
| **Responsabilité** | Gates permissions, public/interne, HITL, (cible) Content Safety. |
| **Limites** | Fondation active sans Azure Content Safety branché. `PermissionManager.requiresExplicitConfirmation` encore minimal — **à enrichir**, pas de second moteur. |

## 2. Architecture interne

**Existe** : `PermissionManager`, `MemoryPermission`, `PublicKnowledge`, `InternalKnowledge`, confirmations Intelligence.  
**À enrichir / préparé** : Azure Content Safety, audit trail utilisateur-visible, politiques modération Fusion.

## 3. Communication

Entrées : texte / action proposée.  
Sorties : allow / deny / require_confirmation + message transparent.  
API : appelée par Core, Intelligence, Orchestrator, Memory.

## 4. Sécurité

Séparation stricte public / interne.  
Explications utilisateur.  
Pas d’override silencieux des refus.

## 5. Intégration FUNET

Publish, commentaires, Fusion modération, Trust Center / settings existants — brancher sans dupliquer UI.

## 6. Intégration Azure

| Service | Rôle |
|---------|------|
| Azure Content Safety (cible) | Scores / catégories |
| (opt.) Vision Safety | Médias |

## 7. Tests

Aujourd’hui : via `jarvis_core_test`, intelligence, agents.  
Cible : `trust_safety_test.dart` dédié + scénarios HITL Web/Mobile.

---

# ST-011 — AI Representative Mode

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Représentation temporaire de l’utilisateur par JARVIS (délégation bornée). |
| **Responsabilité** | Consentement, transparence (« JARVIS représente X »), limites d’action, révocation. |
| **Limites** | **Préparé — hors code V1.** Ne pas inventer d’agent Representative. |

## 2–7. Cible (résumé)

Architecture : consentement scoped + TTL + audit ; actions = sous-ensemble HITL (jamais finance / suppression compte sans validation forte).  
FUNET : badge transparence sur profil / chat.  
Azure : aucun requis.  
Tests : consentement, révocation, refus hors scope — mission dédiée uniquement.

---

# ST-012 — Learning Engine

## 1. Objectif du module

| | |
|--|--|
| **Rôle** | Amélioration continue contrôlée de JARVIS sans altérer les règles fondamentales. |
| **Responsabilité** | Apprentissage opt-in, métriques qualité, garde-fous Tome 5/6/0. |
| **Limites** | **Préparé — hors code V1.** Interdit : apprentissage caché, contournement HITL, dilution public/interne. |

## 2–7. Cible (résumé)

Entrées : feedback explicite utilisateur.  
Sorties : ajustements de stratégies **réversibles** (ResponseStrategy / prefs).  
Protection : Tomes 0/5/6 immuables par apprentissage.  
Tests : non-régression des refus internes + oubli. Mission dédiée uniquement.

---

# Ordre d’implémentation recommandé

1. Stabiliser / enrichir **ST-001 → ST-003 → ST-010** (socle).  
2. Enrichir **ST-004 → ST-007** un agent à la fois (bridge FUNET réel).  
3. Missions dédiées seulement après validation architecture : **ST-008**, **ST-009**, **ST-011**, **ST-012**.  
4. Ne jamais ouvrir plusieurs gros modules en parallèle.

---

# Communication globale entre modules

```
UI FUNET / Micro
    │
    ├─(produit)→ lib/core/voice/* (boucle UI)
    │
    └─(fondation)→ VoiceRuntimeManager (ST-003)
                      → VoiceEngine (Azure Speech)
                      → JarvisRealtimeConversationEngine
                            → IntelligenceLayer (ST-001)
                                  ├─ Memory/Context (ST-002)
                                  ├─ Trust gates (ST-010)
                                  ├─ JarvisActionEngine → FUNET nav
                                  └─ AgentOrchestrator
                                        ├─ Creator (ST-004)
                                        ├─ Fusion (ST-005)
                                        ├─ Social (ST-006)
                                        └─ Vision (ST-007)
```

---

# Maintenance

- Toute évolution d’une ST met à jour **ce Tome 8** + README du module dans le même lot.  
- Régression : `flutter test test/jarvis/`.  
- Secrets : uniquement `--dart-define` / env — jamais commit.  
- Parité : Web + Android (règle `funet-web-android-parity`).

---

# Validation finale du Tome 8

| Critère | Statut rédaction |
|---------|------------------|
| Cohérence Tome 5 (identité, HITL, voix+UI) | OK |
| Cohérence Tome 6 (12 piliers, anti-doublon) | OK |
| Cohérence Tome 7 | OK — communications / cycle / permissions alignés sur `TOME_7_ARCHITECTURE_SYSTEME_JARVIS_V1.md` |
| Compatibilité FUNET (bridges, UI existante) | OK (spécifié) |
| Compatibilité Web / Mobile | OK (exigée dans chaque ST) |
| Absence de contradiction avec code `lib/jarvis/` | OK (états Existe / Préparé explicites) |
| Préparation à l’implémentation | OK — ordre + tests listés |

**Fin du Tome 8.**
