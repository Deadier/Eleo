# Utiliser Eleo

## Essai local

Depuis la racine du dépôt, après installation des [dépendances de simulation](README.md#essai-sur-ordinateur), lancez `python3 Code/eleo.py --simulate --window`. La fenêtre reproduit le LCD de 320 × 240 pixels. Elle affiche les trois angles, le mode et la dernière phrase d'Eleo. Les boutons simulent les capteurs. Entrée valide une phrase et Échap ferme la fenêtre.

Sous Linux, `--simulate` seul ouvre une console. Essayez une ligne à la fois, par exemple `bonjour`, `jeu`, `marionnette`, `triste`, `arrêt`, puis `quitter`. La fin du flux d'entrée ferme aussi le simulateur. Ajoutez `--verbose` pour voir les angles.

La simulation utilise le clavier à la place du microphone et affiche les réponses en texte. Elle n'ouvre ni bus matériel ni connexion réseau.

Pour une présentation automatique, ajoutez `--demo`. Un toucher, une vibration ou une commande interrompt la démonstration. La console se ferme à la fin de son entrée standard. Utilisez `--window` pour garder la fenêtre ouverte sans terminal.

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
| Couper ou rétablir les sons et la synthèse | silence, son |
| Revenir au repos | arrêt, stop |

Les réglages changent par pas de 10 points. Le volume va de 0 à 100 %, la luminosité de 10 à 100 %. Les deux valent 80 % au premier démarrage puis sont mémorisés avec le mode silencieux. L’option `--silent` coupe toute sortie audio pour la session. Le mode silencieux ne désactive pas un micro lancé avec `--voice`. Sur le robot, les commandes parlées nécessitent `--voice`. Les capteurs restent utilisables sans micro. Un appui maintenu 1,5 seconde sur le capteur tactile quitte un jeu, y compris si le réseau tombe.

Un premier toucher déclenche un sourire, un deuxième en moins de deux secondes provoque une réaction plus vive. Une vibration isolée produit la surprise et des vibrations rapprochées la colère. En cas de déclenchement simultané, le toucher est prioritaire. Après cinq minutes au repos, Eleo s’endort et un toucher déclenche un réveil progressif. Ce sommeil est une animation, la reconnaissance vocale reste active si elle a été demandée.

## Déroulement des jeux

- **Gauche droite** — Mémorisez la position de la cible pendant 1,5 seconde. À la question, répondez « gauche » ou « droite » dans les 10 secondes. Le score porte sur cinq manches.
- **Tir** — Attendez chaque cible avant de toucher. La fenêtre mesure la précision du clic. Avec le bouton Touche, le clavier ou le TTP223, le jeu mesure le réflexe. La phase du jeu au début du contact détermine le résultat. Un appui bref est validé au relâchement. Un appui long quitte le jeu sans tir. Une frappe anticipée ou après trois secondes manque la cible. La partie compte dix manches.
- **Danse** — Pendant 30 secondes, donnez le rythme par des tapotements ou des vibrations. Dans la fenêtre, utilisez Clap. Sur le robot avec micro, les pics sonores sont détectés localement. Un bruit fort peut aussi déclencher un mouvement. La reconnaissance de phrases est suspendue pendant la danse. Pour l'interrompre sur le robot, maintenez le capteur tactile.
- **Perroquet** — Eleo répète les phrases reconnues jusqu'à « arrêt » ou « stop ». Quittez ce mode avant de demander une autre activité.
- **Marionnette** — Commandez les expressions à la voix ou au clavier.

## Installation sur Raspberry Pi OS

Le montage de référence utilise la numérotation BCM et les pilotes fournis. Vérifiez le modèle exact du LCD, les canaux et les positions mécaniques dans [config.py](Code/config.py). Utilisez les [schémas SVG](Circuit/) et la [fiche PDF de montage](docs/Eleo-avant-montage.pdf). Les pièces imprimées sont prévues pour le module 2 pouces. Vérifiez les cotes avant collage.

| Élément | Valeur par défaut |
| --- | --- |
| TTP223 et SW-420 | GPIO 17 et 22, actifs hauts par défaut |
| LCD | SPI 0.0, RST 27, DC 25, BL 18 |
| PCA9685 | Bras droit 5, bras gauche 11, base 13 |
| Écran 2 pouces / 2,4 pouces | `--lcd 2` / `--lcd 2.4` |

Activez SPI et I²C via `sudo raspi-config`, puis vérifiez les permissions du compte pour ces bus, les GPIO et l'audio. Utilisez le compte qui exécutera le robot, depuis le répertoire du projet. Le script appelle sudo uniquement pour les opérations système.

```bash
./install_advanced.sh --dry-run
./install_advanced.sh
.venv-pi/bin/python Code/eleo.py --diagnostic --lcd 2
```

Le script installe les paquets système nécessaires et crée `.venv-pi`. Il conserve le pare-feu, la configuration ALSA et les groupes existants. Pour le micro, ajoutez `--voice` à l'installation puis au lancement.

**Confidentialité.** Avec `--voice`, le robot écoute en continu, sans mot de réveil. Les phrases captées peuvent inclure des conversations proches. SpeechRecognition envoie l'audio des phrases à Google via HTTPS pour obtenir du texte en français. La synthèse par eSpeak NG et les effets SoX sont locaux. Le programme n'archive ni audio ni transcription sur le robot. En simulation, les réponses, y compris les répétitions du perroquet, apparaissent dans la console.

## Diagnostic sans mouvement

Arrêtez le service s’il tourne déjà. Le programme, le diagnostic et la calibration partagent un verrou Linux. Un second accès matériel est refusé. Les simulateurs peuvent fonctionner en parallèle.

```bash
.venv-pi/bin/python Code/eleo.py --diagnostic
.venv-pi/bin/python Code/eleo.py --diagnostic --test-audio
```

- Le diagnostic tente chaque contrôle même après une erreur. Il lit le registre MODE1 à l’adresse I²C 0x40 sans commander les servos. Une réponse seule ne prouve pas l’identité de la puce.
- Vérifiez les quatre bandes de couleur du LCD pendant trois secondes. Pendant les six secondes suivantes, touchez puis relâchez le capteur et tapotez la base. Pour chacun, attendez 0 au repos et 1 à l’activation. Les impulsions très brèves peuvent échapper au sondage.
- Par défaut, seules les cartes ALSA sont inventoriées. Avec `--test-audio`, parlez pendant deux secondes puis vérifiez la phrase de test à faible volume. Cette option mesure le niveau du micro localement, sans fichier ni envoi réseau. Baissez d’abord le gain physique de l’amplificateur.
- Un contrôle en erreur donne un code de sortie 1, y compris si le micro facultatif est absent. Le code 0 confirme la fin des sondes. Le rendu, les signaux et le son restent à confirmer par observation. Avec `--simulate`, le diagnostic affiche uniquement la liste des contrôles.

## Calibration des trois axes

Gardez les palonniers déposés et les axes dégagés. La première commande peut repositionner le servo. Pour répéter la procédure sans matériel, lancez `python3 Code/eleo.py --calibrate --simulate`.

```bash
.venv-pi/bin/python Code/eleo.py --calibrate
```

1. Tapez `droit` (canal 5), `gauche` (11) ou `base` (13). La sélection seule n’envoie aucun angle.
2. Vérifiez le centre annoncé, 90° par défaut ou le dernier centre sauvegardé. Tapez `activer` pour commander cet axe seul.
3. Déplacez-le par pas de 1° avec `+` et `-`. Tapez `centre`, `min` et `max` aux positions retenues. Commencez par une plage étroite. Gardez une marge avec les butées et contrôlez le sens et l’encombrement de chaque pièce.
4. Tapez `sauver` pour valider les trois angles strictement croissants et relâcher le servo. `libérer` abandonne les changements de cet axe. `quitter` termine l’outil. Répétez pour les trois axes.
5. Coupez les alimentations avant de fixer les palonniers. Après enregistrement des trois axes, **un lancement normal commande les centres calibrés**. Testez à faible amplitude, vérifiez les limites montées et la liberté des fils avant de démarrer la démonstration.

## Réglages locaux

Le premier lancement matériel crée `~/.config/eleo/config.json`. Le simulateur enregistre ses propres changements dans `~/.config/eleo/simulation.json`. Une calibration simulée ne valide jamais le robot. Modifiez le fichier du compte du service, programme arrêté. Les valeurs sont contrôlées avant l’ouverture des périphériques.

| Clé | Réglage |
| --- | --- |
| `volume`, `brightness` | Entiers de 0 à 100 et de 10 à 100 |
| `muted` | `true` pour couper les sons et la synthèse |
| `vibration_active_low` | `true` pour un SW-420 dont la sortie passe à 0 lors d’une vibration |
| `speed`, `amplitude` | Vitesse de 0.25 à 1.5 et amplitude de 0 à 1, toutes deux à 1 par défaut. Une amplitude nulle maintient le centre calibré. |
| `sleep_after` | Inactivité en secondes, de 30 à 86400, 300 par défaut |
| `axes` | Limites et centres enregistrés par la calibration. Remettre à `{}` après un changement de servo ou de canal pour désactiver les mouvements et recalibrer. |

## Validation avant fermeture

```bash
.venv-pi/bin/python Code/eleo.py --lcd 2
.venv-pi/bin/python Code/eleo.py --demo --silent
```

Lancez une commande à la fois. Essayez le toucher et la vibration séparément, puis ensemble. Si la voix est activée, testez le volume, la luminosité, le jeu et l’appui long. Vérifiez le fonctionnement sans réseau et la reconnexion du micro. Arrêtez avec Ctrl+C et contrôlez la libération des servos et du LCD avant d’activer le service.

## Service facultatif

Le nom historique `emo-robot.service` est conservé pour les installations existantes. Après l'essai manuel, `--service` installe ou remplace l'unité `emo-robot.service` et l'active pour le prochain démarrage. Le script ne démarre pas le robot immédiatement. Si une ancienne unité tourne, arrêtez-la avant tout lancement manuel.

```bash
./install_advanced.sh --service --lcd 2 --dry-run
./install_advanced.sh --service --lcd 2
sudo systemctl start emo-robot.service
journalctl -u emo-robot.service -f
```

Précisez aussi `--voice` lors de la génération du service si l'écoute est souhaitée au démarrage. Après modification d'une unité active, utilisez `sudo systemctl restart emo-robot.service`. Pour désactiver le démarrage automatique et arrêter le robot, utilisez `sudo systemctl disable --now emo-robot.service`.

En cas de difficulté, contrôlez `ls -l /dev/spidev0.0 /dev/i2c-1`, `arecord -l` et `aplay -l` si les outils ALSA sont disponibles. Si le micro manque, Eleo réessaie automatiquement avec un délai progressif de 1 à 30 secondes. Si une dépendance vocale manque, installez-la avant de relancer le programme.
