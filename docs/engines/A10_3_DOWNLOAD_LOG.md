# A10.3 — Journal de téléchargement OLMo (reprise sécurisée)

**Statut artefacts :** 3 shards COMPLETS + SHA-256 OK — `olmo_connected=false`  
**Dépôt :** `allenai/Olmo-3-7B-Instruct`  
**Révision :** `6e5971d9eba42665f5bd5a0fcf047f299ce1dccc`  
**Racine locale :** `%LOCALAPPDATA%\omni-olmo\Olmo-3-7B-Instruct`  
**Licence carte HF :** Apache-2.0  

## Sources officielles

| Source | URL |
| --- | --- |
| Carte modèle | https://huggingface.co/allenai/Olmo-3-7B-Instruct |
| Resolve (revision) | `https://huggingface.co/allenai/Olmo-3-7B-Instruct/resolve/6e5971d9eba42665f5bd5a0fcf047f299ce1dccc/<file>` |
| Tree API | https://huggingface.co/api/models/allenai/Olmo-3-7B-Instruct/tree/6e5971d9eba42665f5bd5a0fcf047f299ce1dccc |
| Projet Ai2 | https://allenai.org/olmo |

## HTTP Range

Vérifié :

- `Accept-Ranges: bytes`
- Requête `Range: bytes=0-0` → `HTTP/1.1 206 Partial Content`
- `Content-Range: bytes 0-0/<size>`
- Reprise `curl -C -` compatible (curl 7.55.1 Windows)

## Empreintes officielles (X-Linked-ETag / SHA-256 LFS)

| Fichier | Octets attendus | SHA-256 (X-Linked-ETag) | Vérif locale |
| --- | ---: | --- | --- |
| `model-00001-of-00003.safetensors` | 4 969 984 976 | `e7bd4c8ba52177a815aee5929cb458a116a65799688d3e51402500a1cb77023c` | OK |
| `model-00002-of-00003.safetensors` | 4 981 161 496 | `ea92aa0499a2ca02400e5d87324009e172bdbfb9809f2ac501485d8224382328` | OK |
| `model-00003-of-00003.safetensors` | 4 644 917 240 | `d50f95e4f2ec5fc4fbce6217cbf54fd1d700928b05e5550c8ee08bf4ba948925` | OK |
| **Total poids** | **14 596 063 712** | — | OK |

> Un fichier `.omni.part` / `.omni.clean` n’est **jamais** traité comme un shard terminé tant que taille + SHA ne matchent pas.

## Chronologie shard 3 (clean)

1. Aucun `curl` actif au démarrage de la reprise propre (2026-12-07).
2. Partiel suspect `model-00003-of-00003.safetensors.omni.part` = **37 552 128** octets — **sauvegardé** puis **quarantiné** (pas réutilisé).
3. Shards 1 et 2 **non touchés** (tailles exactes confirmées).
4. Téléchargement propre vers `*.omni.clean` depuis l’octet 0 (pas de `--max-time`, pas de `--retry-all-errors`).
5. curl exit 0 ; taille = 4 644 917 240 ; SHA-256 identique à l’officiel → promotion vers nom final.
6. Vérification des 3 shards + index → `weights_verify_all.json`.

## État local

| Artefact | État | Taille | Notes |
| --- | --- | ---: | --- |
| Tokenizer (+ config) | OK / testé | — | encode/decode FR/EN/spéciaux OK |
| Shard 1 | **COMPLET** | 4 969 984 976 | size+SHA OK |
| Shard 2 | **COMPLET** | 4 981 161 496 | size+SHA OK |
| Shard 3 | **COMPLET** | 4 644 917 240 | clean download + SHA OK |
| Index `model.safetensors.index.json` | OK | 29 630 | 3 shards / 355 clés |
| Inférence | non | — | gate load matériel REFUSÉ |
| `olmo_connected` | **false** | — | volontaire |

## Erreurs rencontrées

| Erreur | Mitigation |
| --- | --- |
| Timeouts / DNS urllib Python | bascule vers `curl -L --fail -C -` |
| HF hub XET bloqué à 0 B | HTTP resolve + curl |
| Stall curl 0 B/s | kill du curl concerné + reprise `-C -` (un seul processus) |
| Téléchargements Python concurrents | interdit — un shard à la fois |
| `curl --retry-all-errors` inconnu (7.55.1 Win) | retiré des scripts |
| `--max-time` + retry (« Throwing away N bytes ») | abandonné ; téléchargement clean depuis 0 dans `.omni.clean` |

## Outils

- `scripts/a103_clean_download_shard3.py` — DL propre shard 3 + SHA avant promotion
- `scripts/a103_curl_resume_weights.py` — reprise séquentielle curl (sans options incompatibles)
- `scripts/a103_verify_all_shards.py` — size + SHA des 3 shards + index
- `app/foundation_model/artifacts.py` — verify / SHA / partials

## Règles

1. Pas de second `curl` sur le même fichier temporaire.
2. Rename final seulement si `size == expected` **et** (pour shard 3 clean) `sha256 == officiel`.
3. SHA-256 seulement sur shards size-ok.
4. Pas de chargement modèle / inférence / `olmo_connected=true` tant que non validés réellement.
