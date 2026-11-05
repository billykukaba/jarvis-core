# Architecture réelle OMNI

Ce document décrit le code présent dans le dépôt, pas une capacité future.

## Cerveau

| Couche | Emplacement | Ce qu'elle fait vraiment |
|---|---|---|
| Cognitive Super-Core | `app/cognitive_super_core/` | Cycle contexte, mémoire, mission, décision, permission. Les contrats `omni_search`, `veritas`, `real_video` restent non exécutés dans ce cycle. |
| Agents | `app/agent_ecosystem/` | 15 agents et 5 super-agents, dont OMNI AVATAR & MEDIA. Plans et contrôles. Pas d'action externe sans permission. |
| Avatar et média | `app/avatar_media/` | Plans d'identité, runtime, GIF, vidéo, photo et emoji. Aucun maillage, image, frame ou octet GIF n'est écrit. |
| Perception | `app/human_perception/` | Signaux fournis, consentement, estimations. Pas de diagnostic. |
| Création | `app/creative_intelligence/` | Storyboard, jobs, qualité de plan. `frames_rendered` est faux. |
| Autonomie | `app/sovereign_autonomy/` | Missions, firewall, checkpoints, reprise, événements FUNET minimisés. |

## Autonomie

Une mission passe par CREATED, PLANNED, AUTHORIZED, puis RUNNING. Elle peut devenir PAUSED, WAITING, VERIFYING, CORRECTING, COMPLETED, FAILED, CANCELLED ou ESCALATED.

Le checkpoint est une entrée `sovereign.mission.{id}` dans le port mémoire. Un nouveau processus qui reçoit le même port reprend les tâches déjà COMPLETED.

Une publication ou un envoi n'est pas exécuté. Le texte de résultat le dit. Un outil en erreur ne produit pas une confirmation.

L'auto-réparation isole un composant et bascule vers l'edge. `source_modified` reste faux.

## FUNET

Le client `lib/core/omni/omni_sovereign_client.dart` envoie un objectif et des événements. L'interface n'exécute pas la mission.

Le client `lib/core/omni/omni_avatar_media_client.dart` demande un plan d'avatar ou une réaction. La puce « Réactions 3D » du panneau emoji ouvre un aperçu. FUNET n'anime pas le modèle.

## Avatar et média

Un avatar vivant est un asset de runtime (`avatar_runtime`). Une vidéo est un rendu (`video_render`). Un GIF est un export (`gif_export`). Les trois restent distincts.

La même photo maître réutilise l'identité déjà enregistrée. Un trait non observé n'est pas inventé. Les scores restent `measured: false`. `encryption_applied` reste faux : l'isolation est le propriétaire, pas un chiffrement maison.

Les photos, le maillage, le rig, les frames, les GIF et les emojis 3D exigent un modèle externe qui n'est pas installé.

## Limites

Pas d'AGI, pas de conscience, pas de modèle vidéo installé, pas de mesure médicale, pas de P2P actif, pas de GPU mesuré. Le groupe parallèle est planifié puis exécuté dans le processus, sans pool de threads.
