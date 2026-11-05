# OMNI identity

Official product name: **OMNI** (OMNI Core, OMNI Intelligence).

This repository folder remains `omni-core` so existing clones, remotes, and FUNET clients keep working.

## Technical names kept for compatibility

Do not rename these without a coordinated FUNET migration:

| Kind | Examples |
| --- | --- |
| Python packages | `app.omni_agi_core`, `app.omni_unified_memory`, … |
| Engine / schema classes | `OmniAGICoreEngine`, `OmniUnifiedVoiceRecord`, … |
| Registry instances | `omni_agi_core`, `omni_enabled` |
| HTTP paths | `/omni_agi_core/{user_id}`, … |
| Chat history role | `omni` (assistant turns) |
| Voice profile id | `omni_default` |

Matching `/omni_*` paths are rewritten to the `/omni_*` contract (same handlers, no duplicate modules).
