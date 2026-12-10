# OMNI — Feuille de route maître (révisée)

Document de référence pour A9–A18, puis phases B et C.  
**La Phase A n’est pas terminée après A9.**

## Principes durables

- FUNET = corps / interface ; OMNI Core = cerveau.
- Un seul cycle cognitif, une seule mémoire centrale, un seul `AgentOrchestrator` (20 agents, 110 profils, 35 moteurs logiques).
- Pas de second orchestrateur / mémoire / cycle.
- Actions externes irréversibles = HITL + permissions.
- Ne jamais confondre « package installé », « adaptateur branché » et « validation physique ».
- Licences : privilégier MIT / Apache-2.0 / BSD / ISC ; écarter GPL / AGPL / NC par défaut.

## Phase A — état

| Étape | Thème | Statut |
| --- | --- | --- |
| A1–A4 | Cycle, mémoire, agents, personnalité | Acquis logiciels (régressions OK) |
| A5 | Voix / vision / appel | Partiel (logiciel) ; physique reporté |
| A6 | Social / créatif local | Assistance locale validée ; pas de LLM génératif |
| A7 | Autonomie / collaboration | Pont cycle + HITL validé |
| A8 | Moteurs / API / connecteurs | Registre + health + gate validés |
| A9 | Sécurité / confidentialité | Validée techniquement (logiciel) ; **ne clôture pas A** |
| A10 | Foundation Model OLMo | **En cours** — adaptateur + gate ; poids non chargés |
| A11–A19 | Voir inventaire + Mission 0 | **À faire** |

Plan détaillé : `docs/engines/MISSION_0_OLMO_INTEGRATION_PLAN.md`.

## Inventaire technique A10–A18

### A10 — Foundation Model (OLMo / runtime local)

| Composant | État |
| --- | --- |
| Cible `allenai/Olmo-3-7B-Instruct` | Identifiée (Apache-2.0) |
| Adaptateur `app/foundation_model` | Présent ; `olmo_connected=false` |
| Pont cycle `foundation_model` | Présent |
| Poids / tokenizer locaux | **Non téléchargés** |
| Runtime torch/transformers | Absent sur machine actuelle |
| Gate matériel GT 740M 2 Go / 8 Go RAM | Chargement refusé |
| Azure OpenAI | Explicitement non connecté |

Détail : `docs/engines/A10_STATUS.md`, `docs/engines/OLMO_INTEGRATION.md`.  
A11 ne démarre qu’après validation réelle d’A10 (inférence + tests).

### A11 — Voice Intelligence

| Composant | État |
| --- | --- |
| Vosk WAV appareil | Opérationnel (adaptateur A5) |
| SAPI / Hortense TTS | Opérationnel Windows |
| Whisper | Installable éventuellement ; **non branché** |
| Piper | Non branché |
| Wake word / VAD | Spécialistes catalogue (textuels / locaux) ; pas moteur audio temps réel complet |
| Conversation temps réel bi-appareil | WebRTC partiel (signal + loopback) |

Besoin : comparaison Vosk/Whisper sous licences OK, TTS open source optionnel, wake/VAD audio réels, sans casser Hortense.

### A12 — Multimodal Generation

| Composant | État |
| --- | --- |
| Creative intelligence / storyboard | Opérationnel ; `frames_rendered` faux |
| Avatar emoji + visèmes | Opérationnel partiel |
| Génération image / vidéo / voix | Manquant (moteurs absents) |

Besoin : moteurs open source isolés ; jamais inventer un rendu réussi.

### A13 — Knowledge & Retrieval

| Composant | État |
| --- | --- |
| Mémoire sémantique locale | Opérationnelle |
| Embeddings / Sentence Transformers | Manquant |
| Index vectoriel | Manquant |
| Recherche web | Connecteur fermé / non inventée |

Besoin : embeddings + store vectoriel compatibles licence ; isolation par utilisateur.

### A14 — Documents & Research

| Composant | État |
| --- | --- |
| `pdf_reader_agent` / `docx_reader_agent` / spreadsheet agents | Routers/services présents (à valider en mission dédiée) |
| Navigateur / automation | Agents présents ; exécution externe bloquée par défaut |
| Recherche sourcée | Contrats honesty ; pas d’invention |

Besoin : parsers locaux, sandbox, pas d’exfiltration.

### A15 — Advanced Perception

| Composant | État |
| --- | --- |
| OCR Tesseract | Opérationnel |
| YuNet / YOLOX | Opérationnels |
| Caméra appareil FUNET | Contrats OK ; UI physique partielle |
| Capture écran / fusion multimodale profonde | Partiel / manquant |

Besoin : fusion contrôlée sur le cycle existant.

### A16 — World Model & Discovery

| Composant | État |
| --- | --- |
| `WorldModelLayer` / hypothèses | Opérationnels |
| Simulation counterfactual | Opérationnelle |
| Découverte / self-improvement non contrôlée | À garder sous HITL |

Besoin : renforcer garde-fous ; pas d’auto-modification de sources.

### A17 — Device Integration

| Composant | État |
| --- | --- |
| FUNET Web / Android parité (côté app) | Règle projet |
| Micro/caméra appareil → OMNI | Contrats A5 |
| Automatisation OS | Non validée |

Besoin : bridges device sans secrets ; permissions OS explicites.

### A18 — Global Integration

| Composant | État |
| --- | --- |
| Suites de tests A1–A9 | Présentes |
| E2E physique multi-appareils | Non validé |
| Intégration générale FUNET ↔ OMNI | Partielle |

Besoin : campagne E2E honnête (Web + Android + Core).

### A19 — Exécution des commandes FUNET

| Composant | État |
| --- | --- |
| Bridges FUNET ↔ OMNI | Partiels |
| Catalogue d’actions + HITL | À formaliser |
| OLMo → propose action → PermissionBoundary | Contrat A10 ; exécution A19 |

Besoin : aucune action sensible sans confirmation ; journal d’audit ; pas de bypass agents.

## Phases B et C (aperçu)

- **Phase B** : durcissement produit, latence, observabilité locale, parité FUNET complète.
- **Phase C** : construction OMNI V1 selon Tomes 5–8 (fondation → intelligence → mémoire → voix → action → agents), sans exposer le contenu interne.

Les détails C restent dans `docs/omni/bible/` (interne).

## Ordre d’exécution recommandé

A10 → A11 → A13 (souvent bloquant pour A12/A14) → A14 → A15 → A12 → A16 → A17 → A19 → A18 → puis B/C.
