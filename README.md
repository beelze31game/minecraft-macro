# Mincraft Macro — prototype
Décompresser le ZIP source à la racine du dépôt, y compris .github/workflows/build.yml. Dans GitHub Actions, lancer Build Windows si nécessaire. Télécharger les fichiers dans Releases.
F8 dans Minecraft : enregistrer ; F9 : terminer ; + et - du pavé numérique : lecture et arrêt. Sauvegarder et charger les macros JSON depuis l'interface. La lecture s'arrête si Minecraft perd le focus. Ne pas utiliser avec Overwatch. Prototype non testé sous Windows : les mouvements absolus peuvent ne pas fonctionner avec la caméra Minecraft. Pas encore de mode autoclicker indépendant ni de commandes prédéfinies. Utiliser uniquement sur les serveurs autorisant les macros.

## V2.1 Anti-Freeze
F12 : arrêt d'urgence. Les mouvements de souris sont désactivés par défaut et limités à 60 Hz en capture si activés. Les mouvements absolus restent expérimentaux. La lecture s'arrête hors Minecraft. Tester d'abord une macro courte, sans mouvements. Ne pas utiliser en parallèle d'Overwatch. Non testé sous Windows.

## V3.0
Deux onglets : Autoclicker (actions simultanées, CPS, AZERTY/QWERTY) et Macro Recorder. Sélectionner l'onglet puis activer Minecraft avant +. F8/F9 pour enregistrer, - ou F12 pour arrêter. Les mouvements absolus restent optionnels et peuvent être incompatibles avec la caméra Minecraft. Ne pas utiliser avec Overwatch actif. Prototype non testé sous Windows. L'interface cartoon est dessinée avec Tkinter, pas une reproduction exacte de la maquette.
