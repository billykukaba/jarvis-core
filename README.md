# JARVIS Core

Cerveau cognitif autonome (FastAPI) — réutilisable par FUNET et d’autres hosts.

## Démarrage

```powershell
cd C:\Users\dev_prl_pro\jarvis_core
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- Santé : `GET http://127.0.0.1:8000/health`
- Tour officiel : `POST http://127.0.0.1:8000/v1/jarvis/turn`
- Contrat : `GET http://127.0.0.1:8000/v1/jarvis/contract`

## Tests

```powershell
pytest tests\
```

## Documentation & connaissances

Voir `docs/README.md` et `data/knowledge/README.md`.

## Sync faits publics FUNET

```powershell
python scripts/sync_funet_public_knowledge.py
```

## Règle d’architecture

JARVIS Core n’importe jamais l’UI FUNET. Les hosts parlent uniquement via `/v1/jarvis/*` et les contrats `app/host/`.
