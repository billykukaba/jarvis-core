# État de référence A9 — Sécurité et confidentialité

**A9 ne clôture pas la Phase A.** Les étapes A10–A18 restent obligatoires.

| Capacité | Statut | Note |
| --- | --- | --- |
| Firewall `authorize` / niveaux 0–5 | VALIDÉ TECHNIQUEMENT (renforcé) | Injection dans action + payload |
| Identity & rôles granulaires | VALIDÉ TECHNIQUEMENT | `privacy.access` |
| HITL actions sensibles | VALIDÉ TECHNIQUEMENT (réutilisé) | `PermissionBoundary` + sovereign |
| Isolation mémoire multi-utilisateurs | VALIDÉ TECHNIQUEMENT | `MemoryEngine` + tests A9 |
| Shared Context ≠ mémoire privée | VALIDÉ TECHNIQUEMENT | `model_pack` / `shared_context_view` |
| Échanges inter-OMNI | VALIDÉ TECHNIQUEMENT | Bloqués sans consentement ; privé jamais exporté |
| Apprentissage collectif | VALIDÉ TECHNIQUEMENT | Consentement + grant ; poids non mutés |
| Scellement local sensibles | VALIDÉ TECHNIQUEMENT | stdlib si `OMNI_SEAL_KEY` |
| Backup / restore sécurisés | VALIDÉ TECHNIQUEMENT | Confirm + rédaction + anti cross-user |
| Connecteurs / exécution externe | VALIDÉ TECHNIQUEMENT | Gate A8 ; sockets distants fermés |
| Secrets ENV + jeton API optionnel | VALIDÉ TECHNIQUEMENT | Jamais de valeurs exposées |
| Journal rédigé | VALIDÉ TECHNIQUEMENT | `audit_log` |
| Bornes multimodales | VALIDÉ TECHNIQUEMENT | `accept_multimodal` |
| Agents 20 / pas de contournement | VALIDÉ TECHNIQUEMENT | Executor sensible bloqué sans grant |
| Auth OAuth / IAM complet | NON VALIDÉ | Hors périmètre A9 |
| Chiffrement disque complet | NON VALIDÉ | Scellement champ ≠ FDE |
| Phase A complète | NON | A10–A18 restants |

## Transition A10 — démarrée (non terminée)

- Voir `docs/engines/A10_STATUS.md` : adaptateur + gate matériel présents ; poids non chargés ; `olmo_connected=false`.
- Runtime LLM local compatible licence (cible `allenai/Olmo-3-7B-Instruct`, Apache-2.0) — bloqué par matériel actuel.
- Adaptateur isolé derrière le cycle existant (`model_router` reste `NOT_CONNECTED`).
- `olmo_connected` reste faux jusqu’à branchement réel.
- Aucun envoi cloud / Azure par défaut.
- Isolation utilisateur + injection firewall déjà en place pour protéger les prompts.

Références : `docs/engines/OMNI_MASTER_ROADMAP.md`, `docs/engines/OPEN_SOURCE_ENGINES.md`.
