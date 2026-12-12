# Ponytail actif par défaut (toujours applicable)

Demande de l'humain (12/12/2026) : le mode Ponytail (niveau `full`) est actif dans toutes les sessions de ce projet.

- Au début de toute tâche qui touche au code, charger le skill `ponytail:ponytail` avec l'outil Skill, sans attendre
  qu'on le demande ; après un résumé de contexte, le recharger. Sous-agents : le leur demander dans leur consigne.
- L'humain l'arrête avec « stop ponytail » ou « normal mode ».
- Le démarrage automatique du plugin passe par `node` ; s'il est cassé, il échoue sans rien dire : d'où cette règle.
