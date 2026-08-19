# TOME 7 — Architecture Système de JARVIS V1

## Statut

**Interne — Confidentiel**

**Plan de construction officiel** de JARVIS V1.

| Tome | Question | Document |
|------|----------|----------|
| **5** | Qui est JARVIS ? | `docs/jarvis/Tome_5_Bible_Fonctionnement_JARVIS.md` |
| **6** | Quels sont ses grands composants (12 piliers) ? | `docs/jarvis/bible/TOME_6_ARCHITECTURE_FONCTIONNELLE_JARVIS_V1.md` — **validé** |
| **7** | Comment tout le système fonctionne-t-il ensemble ? | **Ce document** |
| **8** | Comment construire chaque module (ST-001…ST-012) ? | `docs/jarvis/bible/TOME_8_SPECIFICATIONS_TECHNIQUES_JARVIS_V1.md` |

Le Tome 6 est **officiellement validé**.  
Le Tome 7 doit être **validé avant** d’implémenter massivement les 12 piliers.  
Sans Tome 7, chaque pilier risque d’être interprété isolément → incohérences, doublons, dépendances fragiles.

---

# Principes système

1. Une seule architecture système officielle.
2. Aucun doublon de responsabilité.
3. Communication **autorisée** uniquement (matrice §3).
4. Trust & Safety et Human-in-the-Loop **avant** toute exécution sensible.
5. Mémoire utilisateur : jamais d’écriture directe hors `MemoryManager` + consentement.
6. Parité Web + Mobile pour tout chemin utilisateur.
7. Réutiliser `lib/jarvis/` et FUNET existants ; bridges injectables.
8. Évolutions = nouveaux agents / connecteurs enregistrés — pas de reconstruction.
9. Boucle UI produit (`lib/core/voice/`) et fondation (`lib/jarvis/`) coexistent ; ne pas fusionner.
10. Piliers **préparés** (8, 9, 11, 12) : pas d’implémentation hors mission dédiée post-validation.

---

# 1. Architecture globale

## 1.1 Schéma de référence

```text
Utilisateur
    │
    ▼
Voice / Texte / Interface FUNET
    │
    ├──────────────────────────────────────┐
    │ (chemin produit UI)                  │ (chemin fondation JARVIS)
    ▼                                      ▼
lib/core/voice/*                    VoiceRuntimeManager (ST-003)
RealtimeConversationEngine          VoiceEngine (Azure Speech mock/live)
JarvisVoiceState                    JarvisRealtimeConversationEngine
    │                                      │
    └──────────────────┬───────────────────┘
                       ▼
                 Jarvis Core
              (greeting, FAQ, nav prep,
               ReasoningEngine Core)
                       │
                       ▼
              Intelligence Layer
         Intention → Cognition → Plan
              → Decision → Response
                       │
        ┌──────────────┼──────────────────┐
        ▼              ▼                  ▼
     Memory         Context         Trust & Safety
   (ST-002)        Manager           (ST-010)
        │              │                  │
        └──────────────┼──────────────────┘
                       ▼
              Agent Orchestrator
                       │
     ┌─────────┬───────┼────────┬─────────┐
     ▼         ▼       ▼        ▼         ▼
  Creator   Fusion   Social   Vision   [futurs agents]
  (ST-004) (ST-005) (ST-006) (ST-007)  (registre)
                       │
                       ▼
               Action Engine
            (JarvisActionEngine)
                       │
                       ▼
                    FUNET
          (nav, Publish, Fusion UI…)
```

## 1.2 Couches (responsabilités)

| Couche | Rôle | Ne fait pas |
|--------|------|-------------|
| **Canaux** (Voice / Texte / UI) | Capturer l’entrée utilisateur | Décider métier |
| **Jarvis Core** | Identité de base, FAQ publique, préparation d’intent simple | Cognition avancée, agents métier |
| **Intelligence Layer** | Comprendre, raisonner, planifier, décider, formuler | Exécuter FUNET directement |
| **Memory / Context** | Session, prefs consenties, références conversationnelles | Accès libre PII |
| **Trust & Safety** | Autoriser / refuser / exiger confirmation | Exécuter |
| **Agent Orchestrator** | Router vers un agent spécialisé | Navigation onglets |
| **Agents** | Domaine métier (Creator, Fusion…) | Écrire mémoire sans gate ; publier sans HITL |
| **Action Engine** | Exécuter commandes FUNET sûres / confirmées | Remplacer les agents |
| **FUNET** | UI et features produit | Contenir la logique cognitive JARVIS |

## 1.3 Anti-doublons système

| A | B | Règle |
|---|---|--------|
| `ReasoningEngine` (Core) | `CognitiveReasoningEngine` | Les deux ; rôles distincts |
| `RealtimeConversationEngine` (core/voice) | `JarvisRealtimeConversationEngine` | Les deux ; UI ≠ fondation |
| `ActionEngine` (engine/, prepare) | `JarvisActionEngine` (action/) | Les deux ; prepare ≠ execute |
| Flutter Azure Speech | `jarvis_core` Python Azure | Clients séparés ; pas de duplication de logique métier dans les deux |

---

# 2. Cycle de vie d’une requête

## 2.1 Exemple canonique

**Utilisateur :** « Jarvis, prépare une Fusion demain avec Neville. »

| Étape | Composant | Action |
|-------|-----------|--------|
| 1 | Canal (voix / texte / UI) | Reçoit l’utterance |
| 2 | Voice Runtime / Conversation *(si voix)* | STT → session dialogue → passe le texte |
| 3 | Jarvis Core *(optionnel)* | Peut reconnaître un intent léger ; ne clôt pas le flux métier |
| 4 | Intelligence Layer — Intention | Intention = créer / planifier Fusion + participant « Neville » + temporalité « demain » |
| 5 | Context Manager | Observe l’utterance ; mémorise cible temporaire `fusion` / entité |
| 6 | Memory Manager | Lit prefs **seulement si autorisé** (langue, créneau habituel…) ; **n’écrit pas** sans consentement |
| 7 | CognitiveReasoning + Planning | Situation : besoin Event Fusion + invité ; plan : vérifier Neville → ouvrir setup Fusion → proposer créneau |
| 8 | Trust & Safety | Pas de donnée sensible interdite ; invitation = confirmation si politique l’exige |
| 9 | Decision Engine | `proceedSafe` (nav) ou `requireConfirmation` (envoi invitation) selon sensibilité |
| 10 | Agent Orchestrator | Route → **Fusion Engine** |
| 11 | Fusion Engine | EventManager + ParticipantManager (infos autorisées) → résultat public-safe |
| 12 | Human-in-the-Loop | Si invitation / notification : confirmation UI **et** vocale |
| 13 | Action Engine | Ouvre Fusion setup / applique commande confirmée via bridge FUNET |
| 14 | Response Strategy | Message clair : ce qui a été préparé, ce qui attend confirmation |
| 15 | TTS / UI | Réponse à l’utilisateur |

## 2.2 Variantes courtes

| Demande | Chemin dominant |
|---------|-----------------|
| « Bonjour Jarvis » | Core `ReasoningEngine` → réponse |
| « Ouvre Flow » | Intention → Decision safe → Action Engine → FUNET |
| « Publie maintenant » | Intelligence → Trust → Decision `requireConfirmation` → HITL → Action |
| « Analyse cette image » | Orchestrator → Vision → (opt.) Creator |
| « Montre ton architecture interne » | Trust / InternalKnowledge → **deny** |

## 2.3 Règle d’or du cycle

> **Comprendre → sécuriser → décider → (confirmer si besoin) → agir → expliquer.**

Aucune étape « agir » avant Trust + Decision. Aucune écriture mémoire permanente avant consentement.

---

# 3. Communication entre les modules

## 3.1 Matrice d’autorisation

Légende : ✅ autorisé · ⚠️ via façade / permission · ❌ interdit · ○ lecture seule / résultat

| De ↓ / Vers → | Core | Intelligence | Memory | Context | Trust | Orchestrator | Agents | Action | FUNET UI | Azure |
|---------------|------|--------------|--------|---------|-------|--------------|--------|--------|----------|-------|
| **Canaux / Runtime** | ✅ | ✅ | ❌ | ○ observe | ○ | ✅ | ❌ | ❌ | ○ états UI | ⚠️ Speech |
| **Jarvis Core** | — | ✅ | ⚠️ | ○ | ✅ | ✅ | ❌ direct | prepare ○ | ❌ direct | ❌ |
| **Intelligence** | ○ | — | ⚠️ | ✅ | ✅ | ✅ | via Orch. | ✅ safe/HITL | ❌ | ❌ |
| **Memory** | ○ | ○ | — | ❌ | ○ | ○ | ❌ callers | ❌ | ❌ | ❌ |
| **Context** | ○ | ✅ | ⚠️ temp | — | ○ | ○ | ○ | ❌ | ❌ | ❌ |
| **Trust** | ✅ | ✅ | ✅ gate | ○ | — | ✅ | ✅ | ✅ gate | ❌ | ⚠️ Safety futur |
| **Orchestrator** | ❌ | ○ result | ⚠️ | ○ | ✅ | — | ✅ | ❌ | ❌ | ❌ |
| **Agents** | ❌ | ○ result | ⚠️ | ○ | ✅ | ○ | ○ collab* | ❌ | ⚠️ bridge | ⚠️ Vision |
| **Action Engine** | ○ | ○ | ❌ | ○ | ✅ | ❌ | ❌ | — | ✅ bridge | ❌ |
| **FUNET UI** | ✅ | ✅ | ⚠️ settings | ○ | ○ | ✅ | ❌ | ✅ | — | ❌ |

\*Collab agents : Vision **peut appeler** Creator (hand-off prévu). Creator **ne modifie pas** Social. Fusion **ne lit pas** messages privés.

## 3.2 Exemples explicites

| Communication | Statut |
|---------------|--------|
| Creator Engine → Intelligence Layer (résultat / demande de plan) | ✅ |
| Creator Engine → Memory Manager (lecture/écriture via autorisation) | ⚠️ |
| Creator Engine → Modifier directement `_preferences` / storage | ❌ |
| Fusion Engine → Action Engine (ouvrir Fusion) | ❌ — repasse Intelligence / Action après décision |
| Agent → Azure keys hardcodées | ❌ |
| Action Engine → FUNET via `FunetNavigationBridge` | ✅ |
| UI produit ↔ fondation voice | ○ coexistence ; pas de merge forcé |

## 3.3 Contrats d’échange

- **Utterance / texte** → Intelligence / Orchestrator  
- **`IntelligenceResult` / `AgentResult`** → couche supérieure (jamais side-effect caché)  
- **`JarvisActionPlan` / `FunetCommandId`** → Action Engine  
- **`MemoryPermissionRequest`** → UI / voix pour consentement  
- **Bridges** (`*FunetBridge`) : injectables, noop par défaut, réversibles  

---

# 4. Priorité des décisions

## 4.1 Chaîne de commandement (dernier mot)

Pour **toute** action demandée :

1. **Intelligence Layer** — analyse intention + situation + plan.  
2. **Trust & Safety** — autorise, refuse, ou marque sensible.  
3. **Decision Engine** — `proceedSafe` | `requireConfirmation` | `proposeOnly` | `deny`.  
4. **Human-in-the-Loop** — si confirmation requise : **l’utilisateur a le dernier mot**.  
5. **Action Engine** — exécute uniquement le périmètre décidé / confirmé.  
6. **Response Strategy** — explique toujours le résultat.

### Règles de priorité

| Conflit | Gagnant |
|---------|---------|
| Agent veut agir vs Trust refuse | **Trust** |
| Plan Intelligence vs utilisateur dit « non » | **Utilisateur** |
| Deux agents réponses divergentes | **Orchestrator** choisit un domaine ; sinon Intelligence arbitrage `proposeOnly` — **jamais** double exécution |
| Core intent simple vs Intelligence plan riche | Intelligence **enrichit** ; Core n’override pas un deny Trust |
| Action Engine vs agent métier | Action = **effets FUNET** ; agent = **conseil / prep métier** |

## 4.2 Actions toujours HITL (liste minimale V1)

- Publier / supprimer contenu  
- Envoyer invitations / messages au nom de l’utilisateur (hors draft local)  
- Accès caméra / micro (OS + politique JARVIS)  
- Écriture mémoire permanente  
- Toute action financière / compte (futur)  

---

# 5. États de JARVIS

## 5.1 États runtime voix (fondation)

Alignés `VoiceRuntimePhase` :

| État | Signification |
|------|----------------|
| `stopped` | Inactif, ressources relâchées |
| `standby` / veille | Prêt (wake word stub armé) |
| `listening` / écoute | Micro ouvert, capture |
| `processing` | STT / compréhension / raisonnement en cours |
| `responding` / réponse | TTS ou affichage réponse |
| `error` | Erreur ; recovery possible |

## 5.2 États cognitifs (logiques)

Peuvent se chevaucher avec le runtime :

| État | Couche |
|------|--------|
| compréhension | IntentionAnalyzer |
| raisonnement | CognitiveReasoningEngine |
| planification | PlanningEngine |
| décision | DecisionEngine |
| exécution | Action Engine / agent (post-HITL) |
| attente confirmation | HITL |
| récupération | Runtime / Conversation après erreur |

## 5.3 États session conversation

`ConversationState` : sujet, dernière action, objectif — **temporaire**, effacé à `endSession`.

## 5.4 Transitions autorisées (voix)

```text
stopped → standby → listening → processing → responding → listening
                 ↘ error → recovery → listening | stopped
any → stopped (endSession / dispose)
```

Interruption (`stop` / barge-in) : `responding` → stop TTS → `listening`.

---

# 6. Gestion des erreurs

Comportements **standards** (tous canaux) :

| Situation | Comportement |
|-----------|--------------|
| **Azure Speech indisponible** | Basculer mock / message clair ; ne pas bloquer texte UI ; retry limité ; log sans secrets |
| **Internet coupé** | Mode dégradé : Core FAQ locale, navigation locale, agents heuristiques ; refuser features cloud avec explication |
| **STT vide / bruit** | Demander reformulation ; rester en écoute ; pas d’action |
| **Deux agents contradictoires** | Un seul agent par tour (router) ; si ambiguïté → `proposeOnly` + question clarifiante |
| **Permission refusée** (OS ou Trust) | Expliquer ; proposer alternative UI ; **ne pas contourner** |
| **Mémoire deny / oubli** | Confirmer oubli ; continuer sans personnalisation |
| **Bridge FUNET absent (noop)** | Réponse vocale/texte OK ; indiquer que l’UI n’a pas été ouverte ; pas de crash |
| **Timeout agent** | `AgentResult` échec contrôlé ; Intelligence formule excuse + retry manuel |
| **Erreur interne inattendue** | État `error` → recovery ; message utilisateur non technique ; pas de fuite stack / Tome interne |

### Priorité recovery

1. Sécurité / privacy (fermer micro, pas de fuite)  
2. Stabilité UI FUNET  
3. Message transparent  
4. Reprise écoute si session active  

---

# 7. Architecture des permissions

## 7.1 Façades obligatoires

| Ressource | Façade unique | Accès direct interdit |
|-----------|---------------|------------------------|
| Mémoire utilisateur / session | `MemoryManager` + `MemoryPermission` | Maps internes, storage |
| Contexte conversation | `ContextManager` | Muter state agent sans observe |
| Données internes | `InternalKnowledge` / Trust | Agents « expliquent » l’interne |
| FAQ publique | `PublicKnowledge` | Mélanger interne dans public |
| Caméra / Vision cloud | `VisionEngine` + permissions OS | Upload sauvage |
| Micro | `MicrophoneManager` / runtime | Écoute permanente cachée |
| Navigation FUNET | `JarvisActionEngine` + bridges | Agents qui pushent des routes |
| Secrets Azure | Config dart-define / env | Hardcode, logs |

## 7.2 Matrice pilier → données

| Pilier / Engine | Temporary | User prefs | System public | System internal | Médias user | Messages privés |
|-----------------|-----------|------------|---------------|-----------------|-------------|-----------------|
| Intelligence | ⚠️ | ⚠️ consent | ✅ | ❌ | ○ via Vision | ❌ |
| Creator | ⚠️ | ⚠️ | ✅ | ❌ | ○ via Vision/Publish | ❌ |
| Fusion | ⚠️ | ⚠️ | ✅ | ❌ | ○ consent live | ❌ |
| Social | ⚠️ | ⚠️ agrégés | ✅ | ❌ | ○ publics | ❌ |
| Vision | ⚠️ | ⚠️ | ✅ | ❌ | ⚠️ permission | ❌ |
| Action | ○ | ❌ | ○ | ❌ | ❌ | ❌ |
| Learning / AI Rep *(préparé)* | ⚠️ opt-in | ⚠️ | ✅ | ❌ | ⚠️ | ❌ |

## 7.3 Droit à l’oubli

`MemoryManager.forgetAllUserData()` : immédiat, prioritaire, ne touche pas à la connaissance système publique.  
Toute UI / voix « oublie » doit appeler cette façade.

---

# 8. Compatibilité future

## 8.1 Extension sans reconstruction

| Extension | Mécanisme officiel |
|-----------|-------------------|
| Nouvel agent | `JarvisSpecializedAgent` + `AgentRegistry.register` + route `AgentRouter` + ST Tome 8 |
| Nouveau service Azure | Connecteur sous `integrations/` ou bridge vers `jarvis_core` — **un** chemin documenté |
| Nouveau modèle IA | Derrière Intelligence / agent ; Core et Action inchangés |
| Nouveau pilier | Validation architecture (Tomes 6/7) **avant** code |
| Nouvelle feature FUNET | Bridge injectable + commande Action Registry + équivalent voix/UI |

## 8.2 Points d’extension stables

- `CommandRegistry` / `FunetCommandId`  
- `AgentRegistry`  
- `*FunetBridge`  
- `MemoryStorage` (implémentations futures consenties / chiffrées)  
- `WakeWordController` (remplacer stub)  
- `VisionConnector` (mock → live)  

## 8.3 Non-négociables à l’évolution

- Tomes 0 / 5 (identité, confidentialité)  
- HITL actions sensibles  
- Séparation public / interne  
- Matrice de communication §3  
- Parité Web + Mobile  

## 8.4 Ordre de construction (post-validation Tome 7)

1. Socle : ST-001, ST-002, ST-003, ST-010 (enrichir sans doublon).  
2. Agents un par un : ST-004 → ST-007 (bridges FUNET réels).  
3. Missions dédiées seulement ensuite : ST-008, ST-009, ST-011, ST-012.  
4. **Ne jamais** coder les 12 piliers en parallèle.

---

# Lien avec le code actuel (`lib/jarvis/`)

Le Tome 7 **décrit** le système cible cohérent avec la fondation déjà présente.  
Il **n’autorise pas** à réécrire FUNET ni à fusionner les chemins voice Core / fondation.  
Toute divergence future code ↔ Tome 7 = bug d’architecture à corriger (doc ou code), pas un second schéma silencieux.

---

# Validation du Tome 7

Avant d’implémenter massivement les piliers, vérifier :

- [ ] Alignement Tome 5 (identité, HITL, voix+UI)  
- [ ] Alignement Tome 6 (12 piliers validés)  
- [ ] Matrice de communication comprise  
- [ ] Chaîne de décision / priorités claire  
- [ ] Erreurs & permissions standardisées  
- [ ] Points d’extension sans reconstruction  
- [ ] Tome 8 ST mises à jour si besoin après validation  

**Fin du Tome 7.**
