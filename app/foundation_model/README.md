# A10 — Foundation Model (OLMo)

Propriétaire : OMNI Core.

OLMo est le **candidat** de modèle linguistique fondamental. Il ne remplace
pas le cycle cognitif, l’orchestrateur, ni la mémoire.

## Variante retenue

- `allenai/Olmo-3-7B-Instruct` (Apache-2.0)
- Poids BF16 officiels ≈ **13,6 Go** (3 shards safetensors)
- Machine actuelle (GT 740M ~2 Go VRAM, ≈8 Go RAM) : **chargement complet refusé**

`olmo_connected` reste **false** jusqu’à une inférence réelle validée **et**
vérifiée dans le cycle OMNI.

## Runtime A10.2

- Choix : **Transformers ≥4.57 + PyTorch** (`transformers_pytorch`)
- Dépendances : voir `requirements-olmo.txt` (+ torch CPU wheel)
- Racine locale : `%LOCALAPPDATA%\omni-olmo\Olmo-3-7B-Instruct`
- Flags : `OMNI_OLMO_LOCAL_PATH`, `OMNI_OLMO_ALLOW_TOKENIZER_DOWNLOAD`,
  `OMNI_OLMO_ALLOW_WEIGHT_DOWNLOAD` (défaut : aucun téléchargement)

## Modules

| Module | Rôle |
| --- | --- |
| `tool_catalog.py` / `tool_parse.py` / `controlled_context.py` | A10.1 |
| `runtime.py` | Probe deps, chemins, stades |
| `backends/transformers_backend.py` | Tokenizer / load / generate / unload |
| `adapter.py` | Façade OMNI (`prepare_runtime`, probes) |

## Principes

- Pas de téléchargement automatique des poids.
- Pas d’Azure / cloud par défaut.
- Appels d’outils uniquement via contrats OMNI + A9.
- Backend d’inférence interchangeable.
