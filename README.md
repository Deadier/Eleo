# Eleo — Robot compagnon sur Raspberry Pi

Eleo est une adaptation du [robot Emo de CodersCafeTech](https://github.com/CodersCafeTech/Emo). Il affiche des expressions animées, réagit au toucher et aux vibrations et coordonne deux bras et une base rotative. Le projet comprend les [modèles 3D](3D%20Design/), les [schémas](Circuit/) et un simulateur local.

## Essai sur ordinateur

Depuis la racine du dépôt sous Linux, avec Python 3.11 ou plus récent, créez un environnement virtuel et installez Pillow.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 Code/advanced_emo.py --simulate --window
```

La fenêtre nécessite Tkinter et un affichage graphique. Pour la console seule, lancez `python3 Code/advanced_emo.py --simulate`. Essayez « touche », « jeu », « gauche droite » ou « arrêt ». Les commandes vocales se saisissent au clavier pendant la simulation.

## Fonctionnalités et limites

- Le robot utilise 11 animations de 320 × 240 pixels et les cinq fichiers WAV présents. Les expressions sans fichier sonore restent silencieuses.
- Les cinq activités sont Gauche droite, Danse, Tir, Perroquet et Marionnette. Le tir utilise le moment du contact sur le robot et la position du clic dans la fenêtre.
- La reconnaissance en français est facultative. Avec `--voice`, le microphone écoute en continu et les phrases captées sont envoyées à Google. La synthèse vocale s'exécute localement.
- Le niveau de batterie, le suivi visuel, le capteur de soulèvement, la mise à jour automatique et le dialogue libre ne sont pas implémentés.

## Utilisation sur Raspberry Pi

Consultez le [guide d'installation et des jeux](ADVANCED_GUIDE.md) avant de démarrer les servos. Vérifiez le modèle d'écran et les limites mécaniques. La commande historique `python3 Code/final.py` lance le même contrôleur que `python3 Code/advanced_emo.py`.

```bash
./install_advanced.sh --dry-run
./install_advanced.sh
.venv-pi/bin/python Code/advanced_emo.py --lcd 2
```

L'installation ordinaire laisse le démarrage automatique désactivé sur une nouvelle installation. Le [dossier technique](IMPROVEMENTS.md) décrit les tests et les vérifications qui restent à mener sur le robot physique.

## Matériel de référence

- Raspberry Pi avec Raspberry Pi OS, GPIO, SPI et I²C accessibles au compte du robot.
- Écran WaveShare 320 × 240 de 2 pouces ou 2,4 pouces avec le pilote correspondant.
- Un capteur tactile TTP223 et un capteur de vibration SW-420.
- Contrôleur PCA9685, deux SG90 pour les bras et un MG90S pour la base, à confirmer selon le montage.
- Haut-parleur, amplificateur PAM8403 et microphone facultatif pour la voix.
- Câbles, plaque de prototypage et alimentations adaptées aux composants.

### Matériel d'impression 3D

1.  **Imprimante 3D** - Pour imprimer les pièces du robot
2.  **Filament PLA** - Couleurs bleu et blanc recommandées
3.  **Vis M3 (10 mm et 15 mm)**

### Outils supplémentaires

1.  **Colle forte** - Pour fixer certains composants
2.  **Tournevis** - Pour les vis M3
3.  **Multimètre** - Pour vérifier les connexions électriques
4.  **Fer à souder** - Si nécessaire pour certaines connexions

## Instructions de montage pour le robot Eleo

### Préparation et impression 3D

-   **Impression des pièces**: Divisez le robot en plusieurs segments pour simplifier l'assemblage. Imprimez la base avec un taux de remplissage de 40 % pour garantir sa robustesse. Les autres composants doivent être imprimés avec un taux de remplissage de 20 % pour optimiser la résistance et l'économie de matériel.

### Assemblage de la base

-   **Installation électrique**: Commencez par installer le module micro USB dans la partie basse pour alimenter le robot. Placez à proximité le capteur de vibrations SW-420 pour qu'il puisse détecter efficacement les vibrations.
-   **Fixation du couvercle**: Utilisez des vis M3 de 10 mm pour attacher solidement le couvercle à la base.

### Configuration des capteurs et de l'affichage

-   **Capteur tactile**: Intégrez un capteur tactile capacitatif dans la tête du robot. Sa petite taille permet une installation discrète et efficace.
-   **Installation de l'écran**: Installez le module LCD choisi pour afficher les expressions du robot. Fixez l'écran avec des supports noirs et sécurisez-le avec un peu de colle forte pour éviter tout mouvement lors de l'utilisation.


### Montage des servomoteurs et de la tête

Montez un servomoteur pour chaque bras et un troisième pour la base. Vérifiez la correspondance des canaux du PCA9685 avec [la configuration](Code/config.py). Installez le haut-parleur dans la tête et raccordez la sortie audio à l'amplificateur. Fixez la tête au corps avec des vis M3 de 15 mm. Testez les composants avant la fermeture du boîtier.

## Attributions des sons

Le projet original indique les sources Freesound suivantes sous licence CC0. Les références Sad et Sleep sont conservées pour attribution, mais leurs fichiers sont absents de ce dépôt.

- **Angry**: Son par kanyonwyvern, disponible sur [Freesound](https://freesound.org/people/kanyonwyvern/sounds/713755/).
- **Blink**: Son par newagesoup, disponible sur [Freesound](https://freesound.org/people/newagesoup/sounds/350359/).
- **Dizzy**: Son par martian, disponible sur [Freesound](https://freesound.org/people/martian/sounds/403002/).
- **Excited**: Son par dersuperanton, disponible sur [Freesound](https://freesound.org/people/dersuperanton/sounds/436168/).
- **Happy**: Son par SergeQuadrado, disponible sur [Freesound](https://freesound.org/people/SergeQuadrado/sounds/636955/).
- **Sad**: Son par SergeQuadrado, disponible sur [Freesound](https://freesound.org/people/SergeQuadrado/sounds/636956/).
- **Sleep**: Son par bsmacbride, disponible sur [Freesound](https://freesound.org/people/bsmacbride/sounds/108517/).

## Fichiers STL
Les modèles 3D pour l'impression des composants du robot sont disponibles dans le dossier `3D Design/STL`. Ces fichiers permettent de personnaliser et de construire votre propre version d'Emo.

## Contribution
Les contributions à Emo sont toujours bienvenues. Que ce soit pour des corrections de bugs, des améliorations de fonctionnalités ou des suggestions de nouvelles idées, n'hésitez pas à créer une issue ou soumettre une pull request.

## Vidéo de présentation
Pour voir Emo en action, regardez la [vidéo de présentation](https://www.youtube.com/watch?v=3RIea8zPLhQ) sur YouTube.

## Licence
Ce projet est sous licence MIT - voir le fichier [LICENSE.md](LICENSE.md) pour les détails.

## Auteurs
- **Coder's Cafe** - *Travail initial* - [CodersCafeTech](https://github.com/CodersCafeTech/Emo)
- Contributions et améliorations par [Deadier](https://github.com/Deadier)

## Remerciements
- Merci à [CodersCafeTech](https://github.com/CodersCafeTech/Emo) pour le projet original qui a inspiré cette version.
- Un grand merci à [ChatGPT](https://chat.openai.com/) pour son aide précieuse dans l'amélioration de ce projet.
