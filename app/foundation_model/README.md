# A10 — Foundation Model (OLMo)

Propriétaire : OMNI Core.

OLMo est le **candidat** de modèle linguistique fondamental. Il ne remplace
pas le cycle cognitif, l’orchestrateur, ni la mémoire.

## Variante retenue

- `allenai/Olmo-3-7B-Instruct` (Apache-2.0)
- Poids BF16 officiels ≈ **13,6 Go** (3 shards safetensors)
- Machine actuelle (GT 740M ~2 Go VRAM, ≈8 Go RAM) : **chargement refusé**

`olmo_connected` reste **false** jusqu’à une inférence réelle validée.

## Principes

- Pas de téléchargement automatique des poids.
- Pas d’Azure / cloud par défaut.
- Appels d’outils uniquement via contrats OMNI + A9.
- Backend d’inférence interchangeable (`unavailable` par défaut).
