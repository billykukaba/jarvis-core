# Mission 0 — Audit global et plan d’intégration OLMo 3 7B

**Type :** audit + planification uniquement (aucune modification fonctionnelle dans cette mission).  
**Cerveau linguistique cible :** `allenai/Olmo-3-7B-Instruct` (Apache-2.0).  
**Principe :** OLMo = LLM central ; OMNI = coordination, permissions, mémoire, moteurs, HITL.  
**Sauvegardes Git de référence :** FUNET `196b161…` · OMNI `60fe39a…` (gitignore) / `d46fd81…` (sauvegarde).

Échelle de maturité (obligatoire) :

| Niv. | Signification |
| ---: | --- |
| 1 | Absente |
| 2 | Documentée seulement |
| 3 | Squelette logiciel |
| 4 | Implémentée mais non connectée |
| 5 | Connectée mais non testée |
| 6 | Testée en simulation / technique |
| 7 | Fonctionnelle avec moteur réel |
| 8 | Validée de bout en bout (FUNET ↔ OMNI, appareils) |

---

## 1. Architecture réellement existante

```
FUNET (hors périmètre Mission 0)
        │  bridges / HTTP
        ▼
 CognitiveSuperCore.run_sync          ◄── cycle UNIQUE
        ├── PermissionBoundary + A9 authorize
        ├── EngineMemoryPort / memory_hub
        ├── MissionEngine + AgentOrchestrator (20) + 110 profils
        ├── Registre 35 moteurs (logique)
        ├── Signaux : social_creative | autonomy | foundation_model | visual_text
        └── OlmoAdapter (backend unavailable par défaut)
                 └── tool_requests → OMNI (jamais exécution directe)
```

### Points d’entrée canoniques

| Rôle | Chemin |
| --- | --- |
| Cycle | `app/cognitive_super_core/orchestration.py` |
| Adaptateur OLMo | `app/foundation_model/` |
| Registre moteurs | `app/engines/registry.py` |
| Agents | `app/agent_ecosystem/` |
| Profils | `app/personality/catalog.py` |
| Privacy A9 | `app/privacy/` + `sovereign_autonomy/security.py` |

**Anti-doublon :** ne pas traiter `omni_unified_*`, `agi_*`, ou routers parallèles comme second cerveau Phase A sans mission dédiée. Le cerveau validé = `CognitiveSuperCore` + `AgentOrchestrator` + mémoire centrale.

---

## 2. Matrice des capacités (état réel)

| Capacité utilisateur | Réutilisation existante | Maturité | Lacune principale |
| --- | --- | ---: | --- |
| Conversation continue | Cycle + chat_action + continuity | 6 | Sans OLMo : réponses non LLM-génératives profondes |
| Intentions / contexte | intent engine + context + memory_layer | 6–7 | Enrichissement LLM manquant |
| Raisonnement / planification | reasoning, planning, decision, world_model | 6–7 | Plans proposés par OLMo absents |
| Recherche Web temps réel | `websearch` HTTP ; registre `search` stub ; searcher agents = None | 3–5 | Brancher searcher sous ConnectorGate |
| Navigation Web | `browser_agent` (CRUD / pas navigateur réel) | 3 | Runtime navigateur sandbox |
| Code (gen / analyse) | agents / tools génériques | 2–3 | Sandbox + outils structurés OLMo |
| Vision images / scènes | YuNet, YOLOX, OCR, agents vision | 6–7 | Fusion profonde + vidéo live |
| Génération image / vidéo | creative_intelligence (storyboard) | 3–5 | Moteurs gen absents (`frames_rendered` faux) |
| STT | Vosk WAV ; SAPI listen | 6–7 | Whisper optionnel ; micro E2E |
| TTS | Hortense / SAPI | 7 | Piper optionnel |
| Mémoire contextualisée | memory_hub, LTM, privacy | 7 | Embeddings / RAG A13 |
| Collaboration agents | orchestrator + collaboration + autonomy | 7 | Boucle A10.5 propose→A9→exécute prouvée (tests) |
| Commandes FUNET | bridges partiels ; HITL | 4–5 | A19 dédié |
| Apprentissage contrôlé | learning engines + HITL | 4–6 | Pas d’auto-modif sources |
| OLMo lui-même | OlmoAdapter + collaboration + cycle | 6–7 | Inférence A10.4 OK ; collab A10.5 OK (propositions simulées + exécution réelle) ; gen dans cycle gated RAM |

---

## 3. Architecture OLMo minimale (ce qu’il faut vraiment)

### À intégrer (requis)

| Composant | Décision | Licence |
| --- | --- | --- |
| Poids Instruct | `allenai/Olmo-3-7B-Instruct` | Apache-2.0 |
| Tokenizer + chat template | même dépôt HF | Apache-2.0 (annoncé) |
| Config modèle | `config.json` HF | avec le modèle |
| Runtime | Transformers ≥4.57 + torch (machine capable) | Apache-2.0 / BSD-like |
| Adaptateur OMNI | `app/foundation_model` (déjà) | propriétaire OMNI |
| Contexte contrôlé | cycle + privacy (déjà) | propriétaire |
| Sorties structurées / tool calling | contrats adaptateur → grants A9 | propriétaire |
| Erreurs / timeout / unload | hardware gate + backend | propriétaire |

### À ne pas intégrer par défaut

| Composant | Motif |
| --- | --- |
| Dolma 3 / Dolci (datasets) | Volume énorme ; inutiles à l’inférence |
| Checkpoints intermédiaires Base/SFT/DPO | Instruct final suffit pour V1 |
| OLMo-core / open-instruct / OLMo-Eval | Outils recherche/entraînement ; non vendored |
| Azure OpenAI | Reporté post-moteurs |
| Remplacement par OLMo 2 | Interdit (stratégie figée sur OLMo 3 7B) |

### Machine actuelle (ne pas contourner)

- RAM ≈ 8 Go · GT 740M 2 Go VRAM · ~785 Go libres  
- **Interdit Mission 0 / A10 immédiat :** téléchargement ~14 Go, inférence BF16, forçage charge  
- Architecture **préparée** pour machine future ≥16–24 Go RAM (idéalement GPU ≥8–12 Go VRAM)

---

## 4. Cartographie moteurs spécialisés & open source

| Capacité | Réutiliser d’abord | Candidat OS si manque | Licence typique | Verdict |
| --- | --- | --- | --- | --- |
| LLM | `foundation_model` | Transformers + OLMo 3 7B | Apache-2.0 | Attendre machine |
| STT | Vosk | faster-whisper (option) | MIT | Comparer en A11 |
| TTS | Hortense | Piper (option) | MIT + voix | Ne pas casser Hortense |
| OCR | Tesseract | — | Apache-2.0 | OK |
| Vision | YuNet MIT, YOLOX Apache-2.0 | — | — | OK |
| Embeddings | — | sentence-transformers | Apache-2.0 | A13 ; taille à valider |
| Vector store | — | Chroma (Apache-2.0) ou FAISS (MIT) | — | Isoler par user |
| Web search | `websearch` DDG | — | — | Brancher sous gate |
| Browser | `browser_agent` | Playwright (Apache-2.0) sandbox | — | A14 ; HITL |
| Image gen | creative storyboard | Stable Diffusion (licence modèle à vérifier) / SDXL | **NC / Restrictives possibles** | Signaler avant adoption |
| Vidéo gen | — | Open-Sora / alternatives | **souvent restrictives** | Audit licence obligatoire |
| Code sandbox | tools | RestrictedPython / subprocess jail | — | A10.5 / A19 |
| WebRTC | aiortc BSD-3 | — | — | A17/A18 |

**Éviter :** GPL/AGPL/NC par défaut ; vosk models NC déjà écartés ; ne pas inventer de rendu réussi.

### Doublons à ne pas créer

- Second cycle / second orchestrateur / seconde mémoire  
- Second « cerveau LLM » hors `OlmoAdapter`  
- Remplacer Vosk/Hortense/OCR/YuNet/YOLOX déjà validés  
- Dupliquer `websearch` dans un nouveau package parallèle  
- Brancher Azure « pour dépanner » OLMo  

---

## 5. Plan détaillé A10 → A19

Ordre recommandé : **A10 → A11 → A13 → A14 → A15 → A12 → A16 → A17 → A19 → A18**.

### A10 — Cerveau central OLMo

| Sous-étape | Contenu | Fichiers | Dépendances | Tests | Critère de validation |
| --- | --- | --- | --- | --- | --- |
| A10.0 | Contrats / gate (FAIT) | `foundation_model/*` | — | `test_foundation_olmo_a10` | `olmo_connected=false` honnête |
| A10.1 | Spec tool schema + prompts système OMNI | `tool_catalog.py`, `tool_parse.py`, `controlled_context.py` | A9 | `test_foundation_a10_1_tools` | **FAIT** — validation humaine avant A10.2 |
| A10.2 | Runtime Transformers/PyTorch | `runtime.py`, `transformers_backend.py`, `requirements-olmo.txt` | A10.1 | `test_foundation_a10_2_runtime` | **FAIT** — deps OK ; load 7B toujours gated |
| A10.3 | Téléchargement poids + tokenizer (confirmé) | `%LOCALAPPDATA%\omni-olmo\…` | A10.2 | checksum + SHA-256 | **Artefacts OK** ; load gated |
| A10.4 | Inférence réelle + `olmo_connected` | adapter + `cpu_disk_offload` | A10.2–3 | real infer | **Fait** (lent ; FR/EN/explain) |
| A10.5 | Boucle tool_requests → agents/moteurs | cycle_bridge, orchestrator | A10.4 + A9 | integration | aucun outil hors grant |
| A10.6 | Raisonnement/plan via OLMo + non-régression A1–A9 | orchestration | A10.5 | regress | suites vertes |
| A10.7 | Clôture A10 | `A10_STATUS.md` | A10.6 | rapport | statut VALIDÉ réel |

**État :** A10.1–A10.6 faits techniquement. Raisonnement/intent/plan + discovery écosystème agents + extraction outils depuis texte OLMo. **A10.7 ne pas démarrer** sans validation humaine A10.6.

### A11 — Intelligence vocale

- Réutiliser Vosk + Hortense ; option Whisper/Piper après comparaison licence/poids  
- Wake/VAD audio ; conversation continue cycle↔OLMo↔TTS  
- Tests : WAV réel, TTS, pas de faux `whisper_connected`  
- Critère : dialogue vocal local sans cloud

### A12 — Intelligence créative

- Storyboard existant ; brancher gen image/vidéo **seulement** si licence OK  
- Avatar/visèmes déjà partiels  
- Critère : rendu réel ou flag honnête `frames_rendered=false`

### A13 — Connaissances et mémoire

- Embeddings locaux + index ; isolation user (A9)  
- Mémoire privée jamais injectée dans OLMo sans grant  
- Critère : RAG local + oubli / seal

### A14 — Documents et recherche Web

- Activer `pdf`/`docx`/spreadsheet sous sandbox  
- Brancher `websearch` + éventuel Playwright sous ConnectorGate + HITL  
- Critère : sources citées ; pas d’invention ; pas d’exfiltration

### A15 — Perception visuelle

- Fusion OCR/YuNet/YOLOX → signal cycle → résumé OLMo  
- Écran / caméra appareil (contrats A5)  
- Critère : image fixture → compréhension structurée

### A16 — World Model et intelligence avancée

- Renforcer `world_model` + planning avec propositions OLMo  
- Self-improvement **sous HITL uniquement**  
- Critère : hypothèses + simulation sans auto-écriture du code

### A17 — Intégration appareils

- Micro/caméra FUNET → OMNI ; WebRTC 2 appareils  
- Pas d’automation OS irréversible sans HITL  
- Critère : Web + Android (parité)

### A19 — Exécution des commandes FUNET *(nouveau dans ce plan)*

- Catalogue d’actions FUNET exposées à OMNI (navigation, publish draft, etc.)  
- OLMo propose → PermissionBoundary → HITL → exécution bridge  
- Critère : action sensible refusée sans confirm ; action autorisée journalisée

### A18 — Unification globale

- Campagne E2E Web + Android + Core  
- Non-régression A1–A17/A19  
- Critère : niveau **8** sur parcours critiques documentés

---

## 6. Risques matériels et confidentialité

| Risque | Mitigation |
| --- | --- |
| OOM / freeze sur 8 Go | Gate refuse load ; pas de DL auto |
| Fausse validation OLMo | `olmo_connected` seulement après infer réelle |
| Licence image/vidéo gen | Audit avant toute intégration |
| Fuite mémoire privée vers LLM | `private_memory_not_sent` + A9 |
| Cloud accidentel | Azure off ; ConnectorGate |
| Doublon cerveau | Un seul `run_sync` |

---

## 7. Première sous-mission exécutable (sans machine lourde)

### A10.1 — Contrats d’outils et contexte contrôlé pour OLMo

**Objectif :** préparer le schéma de collaboration OLMo ↔ moteurs/agents **sans** télécharger les poids.

**Périmètre :**
- Formaliser la liste des outils autorisés (web_search, ocr, vision_detect, memory_recall_public, funet_action_propose, …)  
- Renforcer les messages système / format de sortie JSON dans `contracts.py`  
- Tests unitaires de parsing / refus hors catalogue  
- Mettre à jour `A10_STATUS.md` (sous-étape A10.1)  

**Hors périmètre :** install torch, DL poids, `olmo_connected=true`, Azure, FUNET UI.

**Critères GO pour A10.2 (plus tard) :** machine capable + confirmation humaine téléchargement.

---

## 8. Références

- `docs/engines/A5_STATUS.md` … `A10_STATUS.md`  
- `docs/engines/OLMO_INTEGRATION.md`  
- `docs/engines/OPEN_SOURCE_ENGINES.md`  
- `docs/engines/OMNI_MASTER_ROADMAP.md`  
- Inventaire audit Mission 0 (session) — dépôt `omni-core` HEAD `60fe39a`
