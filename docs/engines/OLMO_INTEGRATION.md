# OLMo × OMNI — Intégration (A10)

## Variante retenue

| Champ | Valeur | Confiance |
| --- | --- | --- |
| Modèle | `allenai/Olmo-3-7B-Instruct` | Vérifié (HF API) |
| Licence poids | Apache-2.0 | Vérifié (card + tag `license:apache-2.0`) |
| Architecture | `Olmo3ForCausalLM` / `olmo3` | Vérifié |
| Paramètres BF16 | 7 298 011 136 | Vérifié (`safetensors.total`) |
| Poids shards | 4 969 984 976 + 4 981 161 496 + 4 644 917 240 = **14 596 063 712 octets** (~13,59 GiB) | Vérifié (tree API) |
| Stages liés | Base / Instruct-SFT / Instruct-DPO / Instruct (RLVR) | Vérifié (model card) |
| Données | Dolma 3 + Dolci (documentées ; **non téléchargées**) | Partiellement vérifié |
| Code Ai2 | OLMo-core, open-instruct, OLMo-Eval | Vérifié (liens officiels) ; **non vendored** |

Sources : https://allenai.org/olmo · https://huggingface.co/allenai/Olmo-3-7B-Instruct · https://github.com/allenai

## Architecture de collaboration (sans second cerveau)

```
Utilisateur / FUNET
        │
        ▼
 CognitiveSuperCore.run_sync  ◄── cycle unique, mémoire unique, orchestrateur unique
        │
        ├── PermissionBoundary / A9 authorize
        ├── MissionEngine / agents (20) / profils (110)
        ├── moteurs (35) via registre
        └── signal foundation_model
                │
                ▼
           OlmoAdapter  ──► backend (unavailable | transformers…)
                │
                ├── texte proposé (si connecté un jour)
                └── tool_requests structurés (jamais d’exécution directe)
                        │
                        ▼
              OMNI valide grants / HITL / ConnectorGate
```

Règles :

- OLMo ne remplace pas OMNI.
- Mémoire privée jamais envoyée au modèle (`private_memory_not_sent_to_foundation_model`).
- `olmo_connected` reste faux tant qu’aucune inférence réelle n’est prouvée.
- Azure hors périmètre A10.

## Runtime recommandé (futur)

| Runtime | Licence code | Compatibilité OLMo 3 | Verdict machine actuelle |
| --- | --- | --- | --- |
| Hugging Face Transformers ≥4.57 | Apache-2.0 | Officiellement supporté | Non installé ; VRAM/RAM insuffisantes |
| vLLM | Apache-2.0 | À valider version | Inadapté (GPU Kepler 2 Go) |
| llama.cpp / GGUF | MIT | **Non démontré** pour arch `olmo3` ici | Non retenu tant que compatibilité exacte non prouvée |
| SGLang | Apache-2.0 | Non vérifié ici | Reporté |

**Recommandation A10 :** garder l’adaptateur + backend `unavailable` ; n’installer Transformers/torch que sur une machine ≥16–24 Go RAM (idéalement GPU moderne ≥8–12 Go VRAM) après validation humaine du téléchargement (~14 Go).

## Sous-étapes restantes

| Id | Contenu | Bloqué par |
| --- | --- | --- |
| A10.2 | Runtime local sur machine compatible | Matériel actuel |
| A10.3 | Poids + tokenizer locaux | Confirmation téléchargement |
| A10.4 | Inférence réelle dans l’adaptateur | A10.2–A10.3 |
| A10.5 | Boucle outils agents ↔ OLMo | A10.4 |
| A10.6 | Tests raisonnement + non-régression | A10.4 |
| A10.7 | Validation finale A10 | A10.6 |
