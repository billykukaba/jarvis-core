# A9 — Confidentialité et garde-fous

Propriétaire : OMNI Core.

Renforce les contrôles déjà présents (`sovereign_autonomy.security`,
`PermissionBoundary`, `ConnectorGate`, `audit_log`). Pas de second orchestrateur,
pas de seconde mémoire, pas de second cycle.

## Modules

- `access` — identité + rôles granulaires
- `guards` — isolation, multimodal, shared context
- `share_gate` — échanges inter-OMNI et apprentissage collectif
- `crypto_box` — scellement local stdlib si `OMNI_SEAL_KEY`
- `backup` — export/restore avec confirmation et rédaction
- `policy` — snapshot de sécurité A9

## Limites

- Pas d’OAuth/IAM complet.
- Scellement local ≠ chiffrement disque système.
- Connecteurs distants restent fermés.
