# Discover Action Layer (Phase 2)

FUNET Discover product intelligence — Tendances / Classements / Paramètres / Contenus.

## Pipeline

Intent → Context → Safety → specialized agent(s) → Plan → **Action Layer** → Result → Bridge → FUNET UI

## Phase 2 additions

- `action_layer.py` — Discover-specific actions (not a second generic Action Engine)
- `permissions.py` — role × action matrix (not a PermissionEngine)
- `automation.py` — SchedulerEngine adapter for Discover alerts
- `/discover_action/execute` — orchestration with `execute=True`

## Reused engines

ContentPreviewEngine · RecommendationEngine · ContextEngine · MemoryEngine · SchedulerEngine
