# Ponytail actif par défaut (toujours applicable)

Demande de l'humain (12/12/2026, niveau `ultra` le 13/12) : le mode Ponytail est actif dans toutes les sessions de ce projet.

- Au début de toute tâche qui touche au code, charger le skill `ponytail:ponytail` avec l'outil Skill et l'argument `ultra`, sans attendre
  qu'on le demande ; après un résumé de contexte, le recharger. Sous-agents : le leur demander dans leur consigne.
- L'humain l'arrête avec « stop ponytail » ou « normal mode ».
- Le démarrage automatique du plugin passe par `node` ; s'il est cassé, il échoue sans rien dire : d'où cette règle.
