# OMNI Avatar & Media

Spécialité d'orchestration. Elle ne remplace pas OMNI 3D FORGE, DIRECTOR, MAESTRO, VFX, VOICE, EMOTION, ni le planner vidéo.

## Trois objets distincts

- Avatar vivant : asset et runtime 3D (`avatar_runtime`). Modes `static` et `animated`.
- Vidéo : rendu média (`video_render`).
- GIF : export animé (`gif_export`).

Aucun des trois n'écrit de maillage, de frame ou d'octets.

## Flux

Photo maître, consentement, extraction d'identité, plan de visage, corps, cheveux, matériau, rig et runtime. Un trait absent des observations reste `not_measured` ou `unobserved`. `invented` reste faux. `identity_identical` reste faux.

Le texte de chat choisit un emoji de la bibliothèque en cache. Sans correspondance, le studio renvoie un concept, pas un modèle.

## Confidentialité

Consentement requis pour avatar, animation, GIF, vidéo et emoji. Un asset n'est lisible ou supprimable que par son `owner_id`. `encryption_applied` est faux.

## Dépendance externe

`external_model_required` est vrai. La génération 3D, photo, vidéo, GIF et emoji animé demande un modèle qui n'est pas installé.
