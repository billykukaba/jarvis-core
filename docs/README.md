# Documentation JARVIS Core

**Projet technique :** `jarvis_core`  
**Produit :** JARVIS (Joint Autonomous Responsive Virtual Intelligence System)

## Organisation

| Dossier | Contenu |
|---------|---------|
| `docs/tomes/public/` | Tomes 1–4 + base publique (identité, histoire JARVIS, vision) |
| `docs/tomes/internal/` | Tomes 5–8, Bible, Q&R 170 — **INTERNE** |
| `docs/architecture/` | Unified Intelligence, Phase C |
| `docs/policies/` | Tome 0 confidentialité |
| `docs/integration/` | Contrats FUNET ↔ JARVIS |
| `data/knowledge/public/` | JSON runtime publics JARVIS |
| `data/knowledge/funet_public/` | Copie synchronisée des faits publics FUNET |
| `data/knowledge/internal/` | Réservé (jamais servi en API publique) |
| `data/knowledge/system/` | Métadonnées système |
| `data/official_company_knowledge.json` | KB officielle runtime (FAQ + règles) |

## Règle d’or

- Source technique des Tomes JARVIS = **ce dépôt**.
- Histoire / mission FUNET produit = source officielle dans le dépôt FUNET ; JARVIS consomme via sync → `data/knowledge/funet_public/`.
- Ne jamais exposer `docs/tomes/internal/` aux utilisateurs finaux.
