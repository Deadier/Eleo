# Utiliser Eleo

## Essai local

Depuis la racine du dépôt, après installation des [dépendances de simulation](README.md#essai-sur-ordinateur), lancez `python3 Code/advanced_emo.py --simulate --window`. La fenêtre reproduit le LCD de 320 × 240 pixels. Elle affiche les trois angles, le mode et la dernière phrase d'Eleo. Les boutons simulent les capteurs. Entrée valide une phrase et Échap ferme la fenêtre.

Sous Linux, `--simulate` seul ouvre une console. Essayez une ligne à la fois, par exemple `bonjour`, `jeu`, `marionnette`, `triste`, `arrêt`, puis `quitter`. La fin du flux d'entrée ferme aussi le simulateur. Ajoutez `--verbose` pour voir les angles.

La simulation utilise le clavier à la place du microphone et affiche les réponses en texte. Elle n'ouvre ni bus matériel ni connexion réseau.

## Commandes

| Intention | Formulations |
| --- | --- |
| Saluer | bonjour, salut, hello |
| Sourire | content, heureux |
| Autres expressions | triste, colère, en colère, excité, neutre, cligne |
| Ouvrir le menu | jeu |
| Lancer directement une activité | gauche droite, danse, tir, perroquet, marionnette |
| Régler le volume des sons et de la voix | volume plus, volume moins |
| Régler le rétroéclairage | luminosité plus, luminosité moins |
| Revenir au repos | arrêt, stop |

Les réglages changent par pas de 10 points. Le volume va de 0 à 100 %, la luminosité de 10 à 100 %. Les deux repartent à 80 % au démarrage. Sur le robot, les commandes parlées nécessitent `--voice`. Les capteurs restent utilisables sans micro. Un appui maintenu 1,5 seconde sur le capteur tactile quitte un jeu, y compris si le réseau tombe.

## Déroulement des jeux

- **Gauche droite** — Mémorisez la position de la cible pendant 1,5 seconde. À la question, répondez « gauche » ou « droite » dans les 10 secondes. Le score porte sur cinq manches.
- **Tir** — Attendez chaque cible avant de toucher. La fenêtre mesure la précision du clic. Avec le bouton Touche, le clavier ou le TTP223, le jeu mesure le réflexe. Une frappe anticipée ou après trois secondes manque la cible. La partie compte dix manches.
- **Danse** — Pendant 30 secondes, donnez le rythme par des tapotements ou des vibrations. Dans la fenêtre, utilisez Clap. Sur le robot avec micro, les pics sonores sont détectés localement. Un bruit fort peut aussi déclencher un mouvement. La reconnaissance de phrases est suspendue pendant la danse. Pour l'interrompre sur le robot, maintenez le capteur tactile.
- **Perroquet** — Eleo répète les phrases reconnues jusqu'à « arrêt » ou « stop ». Quittez ce mode avant de demander une autre activité.
- **Marionnette** — Commandez les expressions à la voix ou au clavier.

## Installation sur Raspberry Pi OS

Le montage de référence utilise la numérotation BCM et les pilotes fournis. Vérifiez le modèle exact du LCD, les canaux et les positions mécaniques dans [config.py](Code/config.py). Le dessin d'écran montre un module de 2,4 pouces. Le programme conserve le pilote historique de 2 pouces par défaut.

| Élément | Valeur par défaut |
| --- | --- |
| TTP223 et SW-420 | GPIO 17 et 22, front montant |
| LCD | SPI 0.0, RST 27, DC 25, BL 18 |
| PCA9685 | Bras droit 5, bras gauche 11, base 13 |
| Écran 2 pouces / 2,4 pouces | `--lcd 2` / `--lcd 2.4` |

Activez SPI et I²C via `sudo raspi-config`, puis vérifiez les permissions du compte pour ces bus, les GPIO et l'audio. Utilisez le compte qui exécutera le robot, depuis le répertoire du projet. Le script appelle sudo uniquement pour les opérations système.

```bash
./install_advanced.sh --dry-run
./install_advanced.sh
.venv-pi/bin/python Code/advanced_emo.py --lcd 2
```

Le script installe les paquets système nécessaires et crée `.venv-pi`. Il conserve le pare-feu, la configuration ALSA et les groupes existants. Pour le micro, ajoutez `--voice` à l'installation puis au lancement.

**Confidentialité.** Avec `--voice`, le robot écoute en continu, sans mot de réveil. Les phrases captées peuvent inclure des conversations proches. SpeechRecognition envoie l'audio des phrases à Google via HTTPS pour obtenir du texte en français. La synthèse par eSpeak NG et les effets SoX sont locaux. Le programme n'archive ni audio ni transcription sur le robot. En simulation, les réponses, y compris les répétitions du perroquet, apparaissent dans la console.

## Vérification sur le montage

1. Vérifiez les butées et ajustez les limites de chaque servo avant les essais mécaniques. Au lancement, vérifiez l'animation complète, son orientation et la position médiane des trois axes.
2. Touchez brièvement le capteur pendant une animation. Vérifiez la réaction joyeuse, le son puis le retour au repos. Vérifiez séparément le capteur de vibration.
3. Avec le micro actif, essayez « luminosité moins », « volume moins » puis « jeu ». Vérifiez les effets sur le matériel et le retour au repos par appui long.
4. Testez le fonctionnement sans réseau puis sans micro. Les capteurs et les animations doivent rester disponibles.
5. Arrêtez avec Ctrl+C. Vérifiez la libération des servos et du LCD puis relancez le programme avant d'activer le démarrage automatique.

## Service facultatif

Après l'essai manuel, `--service` installe ou remplace l'unité `emo-robot.service` et l'active pour le prochain démarrage. Le script ne démarre pas le robot immédiatement. Si une ancienne unité tourne, arrêtez-la avant tout lancement manuel.

```bash
./install_advanced.sh --service --lcd 2 --dry-run
./install_advanced.sh --service --lcd 2
sudo systemctl start emo-robot.service
journalctl -u emo-robot.service -f
```

Précisez aussi `--voice` lors de la génération du service si l'écoute est souhaitée au démarrage. Après modification d'une unité active, utilisez `sudo systemctl restart emo-robot.service`. Pour désactiver le démarrage automatique et arrêter le robot, utilisez `sudo systemctl disable --now emo-robot.service`.

En cas de difficulté, contrôlez `ls -l /dev/spidev0.0 /dev/i2c-1`, `arecord -l` et `aplay -l` si les outils ALSA sont disponibles. Si le micro manque au démarrage, relancez le programme une fois le périphérique connecté.
