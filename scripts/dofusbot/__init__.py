"""Client Dofus 1.29.1 sans interface (« headless ») pour piloter un personnage bot sur le serveur local.

Modules :
  - net   : connexion realm (4444) + jeu (5555), envoi/réception des paquets, création du personnage ;
  - world : cartes lues dans la base du jeu actif (cases praticables, déclencheurs), A*, encodage des chemins ;
  - db    : accès MariaDB en lecture + compte bot idempotent.

Point d'entrée : scripts/bot.py
"""
