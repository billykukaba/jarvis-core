# OMNI Human Perception

Propriétaire : OMNI Core.

Cette couche reçoit des signaux déjà extraits (observations, échantillons, transcriptions) et les fusionne. Elle ne lance pas de modèle pixel, ne conserve pas la vidéo ou l'audio bruts, et ne produit pas de diagnostic médical.

Flux : consentement → qualité → vision / audio / vitaux → fusion → état dérivé → boucle de perception.

Les agents OMNI LISTENER, COPILOT et ECO sont réutilisés. Les registres historiques (vision, caméra, visage, voix) restent des stockages et ne sont pas dupliqués.

FUNET envoie uniquement ce que l'utilisateur a autorisé et affiche l'état des capteurs.
